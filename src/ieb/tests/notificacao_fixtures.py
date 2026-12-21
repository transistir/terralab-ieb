"""Fixtures dos testes da notificação de finalização (Issues #68 e #63.2).

Módulo de apoio: sem prefixo `test*`, não é descoberto pelo runner.
Importa apenas símbolos que já existem em produção; helpers novos de teste
(`_patch_envio`, `BackendParcial`, PDFs reais) vivem aqui para que os
módulos de teste não importem símbolo novo de produção.
"""
import contextlib
import io
import json
import os
import random
import shutil
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.test import Client, override_settings

from ieb.models import (
    Atividade, AtividadeRegistro, AtividadeRegistroFoto,
    AtividadeRegistroListaPresenca, Componente, Projeto,
)

from .helpers import ATIVIDADES_TEST_DATA, _vincular_usuario_equipe

DESCRICAO_FINALIZAVEL = (
    'r-fin com descricao longa suficiente para passar validacao '
    'de oitenta caracteres exigida.'
)


def aviso_esperado(pk, url):
    """Corpo institucional EXATO do aviso (D4) — texto fixo, sem dados."""
    return (
        'Olá,\n\n'
        f'O registro de atividade nº {pk} foi finalizado no TerraLab.\n\n'
        f'Acesse: {url}\n\n'
        'O acesso exige login no TerraLab e papel no projeto do registro. '
        'Por proteção de dados pessoais, este aviso não traz anexos nem '
        'dados do registro.'
    )


class NotificacaoFixtureMixin:
    """Dev danida + autor vinculado a equipe + rascunho completo por teste."""

    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command
        cls._tmp = tempfile.NamedTemporaryFile('w', delete=False, suffix='.json')
        json.dump(ATIVIDADES_TEST_DATA, cls._tmp)
        cls._tmp.close()
        call_command('setup_dados_dev_danida', json=cls._tmp.name, verbosity=0)

        User = get_user_model()
        cls.autor, _ = User.objects.get_or_create(
            username='autor-notif', defaults={'is_active': True})
        cls.autor.email = 'autor-notif@ieb.org'
        cls.autor.set_password('x')
        cls.autor.save()
        _vincular_usuario_equipe(cls.autor)

    @classmethod
    def tearDownClass(cls):
        try:
            os.unlink(cls._tmp.name)
        except FileNotFoundError:
            pass
        super().tearDownClass()

    def setUp(self):
        self.client = Client(enforce_csrf_checks=False)
        self.projeto = Projeto.objects.first()
        self.comp = Componente.objects.filter(projeto=self.projeto).first()
        self.atv = Atividade.objects.filter(componente__projeto=self.projeto).first()
        # Espelha a derivação do form: equipe_projeto vem do vínculo do autor.
        self.rascunho = AtividadeRegistro.objects.create(
            projeto=self.projeto, componente=self.comp, atividade=self.atv,
            data_inicio='2026-01-01', data_final='2026-01-10',
            descricao=DESCRICAO_FINALIZAVEL, local='L', usuario=self.autor,
            email_organizacao='org@parceiro.org',
            equipe_projeto=self.autor.membroequipe.equipe.equipeprojeto_set.get(
                projeto=self.projeto),
        )

    @property
    def PAYLOAD_FINALIZAR_V2(self):
        """Payload de criação v2 com finalizar (test_form_v2_a1_email_mon.py)."""
        return {
            'projeto': str(self.projeto.pk),
            'componente': str(self.comp.pk),
            'atividade': str(self.atv.pk),
            'data_inicio': '2026-01-01',
            'data_final': '2026-01-10',
            'descricao': DESCRICAO_FINALIZAVEL,
            'local': 'L',
            'email_organizacao': 'org@parceiro.org',
            'submit_action': 'finalizar',
        }

    def _finalizar_registro(self):
        """Marca o rascunho como finalizado direto no banco (sem rota)."""
        AtividadeRegistro.all_objects.filter(pk=self.rascunho.pk).update(
            status=AtividadeRegistro.STATUS_FINALIZADO)

    def _zerar_reserva(self):
        AtividadeRegistro.all_objects.filter(pk=self.rascunho.pk).update(
            notificacao_enviada_em=None)

    @contextlib.contextmanager
    def _mock_envio(self, **kwargs):
        """Um único MagicMock nos dois bindings de enviar_email_notificacao.

        - ieb.views.helpers_notificacao.enviar_email_notificacao (caminho real)
        - ieb.views.helpers.enviar_email_notificacao (guarda: desde a D4 o hub
          não importa mais a função; se alguém reintroduzir a chamada pelo
          hub, T2 passa a contar 2 envios e falha)
        """
        mock = MagicMock(**kwargs)
        with patch('ieb.views.helpers_notificacao.enviar_email_notificacao', mock):
            with patch('ieb.views.helpers.enviar_email_notificacao', mock):
                yield mock


@contextlib.contextmanager
def _patch_envio(pdf=b'%PDF-fake', backend=None):
    """Patch dos bindings REAIS de envio em helpers_notificacao.

    - gerar_pdf → MagicMock devolvendo `pdf` (os invólucros dos testes C2
      chamam o gerar_pdf real de ieb.views.helpers_utils);
    - EmailBackend → MagicMock cujo return_value.send_messages devolve
      `len(msgs)` (sucesso) — ou o backend falso passado em `backend`.
    """
    mock_be = MagicMock()
    if backend is not None:
        mock_be.return_value = backend
    else:
        mock_be.return_value.send_messages.side_effect = len
    with patch('ieb.views.helpers_notificacao.gerar_pdf',
               return_value=pdf) as mock_pdf:
        with patch('ieb.views.helpers_notificacao.EmailBackend', mock_be):
            yield mock_pdf, mock_be


def _mensagens(mock_be):
    """Mensagens capturadas pelo send_messages falso ([] se nada enviado).

    `call_args.args[0]` é a lista de mensagens passada ao backend.
    """
    chamadas = mock_be.return_value.send_messages.call_args_list
    return chamadas[0].args[0] if chamadas else []


@contextlib.contextmanager
def _patch_backend():
    """Patch só do EmailBackend (integração real de PDF: gerar_pdf real)."""
    mock_be = MagicMock()
    mock_be.return_value.send_messages.side_effect = len
    with patch('ieb.views.helpers_notificacao.EmailBackend', mock_be):
        yield mock_be


@contextlib.contextmanager
def _gerar_pdf_com_enchimento(enchimento):
    """Invólucro: página de listas real + página de enchimento (pypdf).

    O `gerar_pdf` do binding real continua sendo chamado; só a página
    "Listas de presença" sai com uma página extra, para o estouro vir
    da página e da mescla (cenários X10/X11/X14 do limite).
    """
    from ieb.views.helpers_utils import gerar_pdf as gerar_pdf_real

    def wrapper(template_src, context_dict):
        pdf = gerar_pdf_real(template_src, context_dict)
        if template_src == 'atividade_registro_pdf_listas.html':
            from pypdf import PdfReader, PdfWriter
            writer = PdfWriter()
            writer.append(PdfReader(io.BytesIO(pdf)))
            writer.append(PdfReader(io.BytesIO(enchimento)))
            saida = io.BytesIO()
            writer.write(saida)
            pdf = saida.getvalue()
        return pdf

    with patch('ieb.views.helpers_notificacao.gerar_pdf',
               side_effect=wrapper):
        yield


class BackendParcial:
    """Backend falso: entrega as `entregar` primeiras mensagens e levanta."""

    def __init__(self, entregar=0, erro=None):
        self.entregar = entregar
        self.erro = erro
        self.entregues = []

    def send_messages(self, mensagens):
        self.entregues.extend(mensagens[:self.entregar])
        if self.erro is not None:
            raise self.erro
        return len(self.entregues)


class MidiaTempMixin:
    """MEDIA_ROOT temporário por classe, DENTRO de ieb/ (não em /tmp).

    O xhtml2pdf só lê arquivos sob a raiz do documento (/app/src quando os
    testes rodam no container): uma árvore em /tmp faria a foto do X1 sair
    do PDF ("Blocked by the resource policy"). A pasta é apagada ao fim da
    classe e o diretório-base volta ao estado vazio.
    """

    @classmethod
    def setUpClass(cls):
        base = Path(__file__).resolve().parents[1] / 'media-testes'
        base.mkdir(exist_ok=True)
        cls._base_midia = base
        cls._raiz_midia = Path(tempfile.mkdtemp(prefix='notif-63-2-', dir=str(base)))
        cls._override_midia = override_settings(
            MEDIA_ROOT=str(cls._raiz_midia / 'media'))
        cls._override_midia.enable()
        try:
            super().setUpClass()
        except BaseException:
            cls._override_midia.disable()
            shutil.rmtree(cls._raiz_midia, ignore_errors=True)
            cls._limpar_base_midia()
            raise

    @classmethod
    def tearDownClass(cls):
        cls._override_midia.disable()
        shutil.rmtree(cls._raiz_midia, ignore_errors=True)
        cls._limpar_base_midia()
        super().tearDownClass()

    @classmethod
    def _limpar_base_midia(cls):
        with contextlib.suppress(OSError):
            cls._base_midia.rmdir()


# ─── Helpers de PDF real (integração xhtml2pdf + pypdf + Pillow) ───

def pdf_com_texto(texto):
    """PDF real de 1 página (xhtml2pdf) contendo `texto` como marcador."""
    from xhtml2pdf import pisa
    html = ('<html><head><meta charset="UTF-8"></head><body>'
            f'<p>{texto}</p></body></html>')
    buf = io.BytesIO()
    pisa.CreatePDF(io.BytesIO(html.encode('utf-8')), dest=buf)
    return buf.getvalue()


def png_ruido(largura, altura, semente=42):
    """PNG de ruído determinístico (semente fixa) do tamanho pedido."""
    from PIL import Image
    rng = random.Random(semente)
    img = Image.new('RGB', (largura, altura))
    img.putdata([(rng.randrange(256), rng.randrange(256), rng.randrange(256))
                 for _ in range(largura * altura)])
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    return buf.getvalue()


def _bloco_pdf_de_imagem(bytes_imagem):
    """PDF (Pillow → pypdf round-trip) de 1 página a partir da imagem."""
    from PIL import Image, ImageOps
    from pypdf import PdfReader, PdfWriter
    img = Image.open(io.BytesIO(bytes_imagem))
    img.load()
    img = ImageOps.exif_transpose(img).convert('RGB')
    buf = io.BytesIO()
    img.save(buf, 'PDF',
             resolution=max(72, img.width / 8.27, img.height / 11.69))
    writer = PdfWriter()
    writer.append(PdfReader(io.BytesIO(buf.getvalue())))
    saida = io.BytesIO()
    writer.write(saida)
    return saida.getvalue()


def jpeg_solido(largura=400, altura=300):
    """JPEG válido (foto) para incorporação no relatório."""
    from PIL import Image
    buf = io.BytesIO()
    Image.new('RGB', (largura, altura), color='steelblue').save(
        buf, format='JPEG')
    return buf.getvalue()


def criar_lista(registro, nome, bytes_arquivo):
    lista = AtividadeRegistroListaPresenca(atividade_registro=registro)
    lista.arquivo.save(nome, ContentFile(bytes_arquivo), save=True)
    return lista


def criar_foto(registro, nome, bytes_arquivo):
    foto = AtividadeRegistroFoto(atividade_registro=registro)
    foto.foto.save(nome, ContentFile(bytes_arquivo), save=True)
    return foto


def anexo_do_autor(mock_be):
    """Bytes do anexo PDF da mensagem que o carrega (autor após o GREEN)."""
    for msg in _mensagens(mock_be):
        if msg.attachments:
            return msg.attachments[0][1]
    return b''


def paginas_pdf(bytes_pdf):
    from pypdf import PdfReader
    return PdfReader(io.BytesIO(bytes_pdf)).pages


def texto_pdf(bytes_pdf):
    """Texto normalizado de TODAS as páginas (espaços em branco colapsados)."""
    return ' '.join(
        ' '.join(pagina.extract_text().split()) for pagina in paginas_pdf(bytes_pdf))


def textos_paginas(bytes_pdf):
    """Texto normalizado, uma entrada por página (índice preservado)."""
    return [' '.join(pagina.extract_text().split())
            for pagina in paginas_pdf(bytes_pdf)]
