"""Fixtures dos testes de mídia protegida (Issue #63.1, plano v2 §4).

Módulo de apoio: sem prefixo `test*`, não é descoberto pelo runner.
Importa apenas símbolos que JÁ existem em produção — os novos
(`user_pode_ver_anexos`, `ieb.views.midia_protegida`) são importados
dentro de cada teste, para o RED falhar por teste e não por módulo.

Árvore temporária por classe de teste (MEDIA_ROOT aponta para
`<raiz>/media` durante toda a classe):

    <raiz>/media/{fotos, fotos/thumbnails, listas_presenca, fotos_bak}
    <raiz>/media_bak/segredo.jpg    irmão de prefixo semelhante ao MEDIA_ROOT
    <raiz>/fora/segredo.txt         irmão qualquer, fora do MEDIA_ROOT

`<raiz>/media` é apagado e recriado a cada `setUp` (mutações de disco de
um teste não vazam para o seguinte). Registros ficam em `setUpTestData`;
os anexos são recriados por teste (o TestCase reverte o banco, o disco não).

Usuários: `membro` (equipe A, autor), `colega_a` (equipe A), `colega`
(equipe B), `sem_papel` (equipe C), `sem_equipe` e `admin` (is_staff,
sem equipe). Equipes A e B têm EquipeProjeto em P; equipe C só em Q.
Registros em P: `finalizado`, `rascunho`, `excluido` (autor = membro) e
`sub` (finalizado no subprojeto S, projeto_pai = P, sem herança).
"""
import shutil
import tempfile
from io import BytesIO
from pathlib import Path

from django.contrib.auth import get_user_model
from django.core.files.base import ContentFile
from django.test import TestCase, override_settings
from django.utils import timezone
from PIL import Image

from ieb.models import (
    AtividadeRegistro,
    AtividadeRegistroFoto,
    AtividadeRegistroListaPresenca,
    Equipe,
    EquipeProjeto,
    Instituicao,
    MembroEquipe,
    Projeto,
)


def _jpeg_base():
    buf = BytesIO()
    Image.new('RGB', (1, 1), color='red').save(buf, format='JPEG')
    return buf.getvalue()


# Gerado uma vez por processo; o marcador entra DEPOIS do marcador de fim
# (EOI) do JPEG — o PIL lê a imagem normalmente e o FileResponse entrega
# os bytes com o marcador, que os testes procuram no corpo.
_JPEG_BASE = _jpeg_base()


def _jpeg_com_marcador(marcador):
    return _JPEG_BASE + b'-' + marcador


def _pdf_com_marcador(marcador):
    return b'%PDF-1.4\n%% ' + marcador


class MidiaFixtureMixin(TestCase):
    """Usuários, projetos, registros e arquivos da fatia 63.1."""

    # Marcadores únicos por arquivo; os testes afirmam presença/ausência.
    MARCADOR_FOTO_FINA = b'SEGREDO-FOTO-FINALIZADO'
    MARCADOR_FOTO_RASC = b'SEGREDO-FOTO-RASCUNHO'
    MARCADOR_FOTO_EXCL = b'SEGREDO-FOTO-EXCLUIDO'
    MARCADOR_FOTO_SUB = b'SEGREDO-FOTO-SUBPROJETO'
    MARCADOR_LISTA_FINA = b'SEGREDO-LISTA-FINALIZADO'
    MARCADOR_LISTA_RASC = b'SEGREDO-LISTA-RASCUNHO'
    MARCADOR_LISTA_EXCL = b'SEGREDO-LISTA-EXCLUIDO'
    MARCADOR_LISTA_SUB = b'SEGREDO-LISTA-SUBPROJETO'
    MARCADOR_FORA = b'SEGREDO-FORA-ARVORE'
    MARCADOR_MEDIA_BAK = b'SEGREDO-MEDIA-BAK'
    MARCADOR_FOTOS_BAK = b'SEGREDO-FOTOS-BAK'
    MARCADOR_OUTRA_PASTA = b'SEGREDO-OUTRA-PASTA'

    @classmethod
    def setUpClass(cls):
        cls._raiz = Path(tempfile.mkdtemp(prefix='midia-63-1-'))
        cls._override_midia = override_settings(
            MEDIA_ROOT=str(cls._raiz / 'media'))
        cls._override_midia.enable()
        try:
            super().setUpClass()
        except BaseException:
            # desligar o override antes de sair, senão a classe quebra
            # fica com MEDIA_ROOT apontando para uma raiz apagada
            cls._override_midia.disable()
            cls._limpar_raiz()
            raise

    @classmethod
    def tearDownClass(cls):
        cls._override_midia.disable()
        cls._limpar_raiz()
        super().tearDownClass()

    @classmethod
    def _limpar_raiz(cls):
        shutil.rmtree(cls._raiz, ignore_errors=True)

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.inst = Instituicao.objects.create(
            nome='Org Teste 63', sigla='OT63')
        cls.equipe_a = Equipe.objects.create(
            nome='Equipe A 63', cargo='Analista', cpf='11111111111',
            instituicao=cls.inst)
        cls.equipe_b = Equipe.objects.create(
            nome='Equipe B 63', cargo='Analista', cpf='22222222222',
            instituicao=cls.inst)
        cls.equipe_c = Equipe.objects.create(
            nome='Equipe C 63', cargo='Analista', cpf='33333333333',
            instituicao=cls.inst)
        cls.projeto_p = Projeto.objects.create(
            nome='Projeto P 63', nome_fant='P63')
        cls.projeto_q = Projeto.objects.create(
            nome='Projeto Q 63', nome_fant='Q63')
        cls.projeto_s = Projeto.objects.create(
            nome='Subprojeto S 63', nome_fant='S63', projeto_pai=cls.projeto_p)
        cls.ep_a = EquipeProjeto.objects.create(
            equipe=cls.equipe_a, projeto=cls.projeto_p)
        cls.ep_b = EquipeProjeto.objects.create(
            equipe=cls.equipe_b, projeto=cls.projeto_p)
        EquipeProjeto.objects.create(equipe=cls.equipe_c, projeto=cls.projeto_q)

        cls.membro = User.objects.create_user('membro', password='p')
        cls.colega_a = User.objects.create_user('colega_a', password='p')
        cls.colega = User.objects.create_user('colega', password='p')
        cls.sem_papel = User.objects.create_user('sem_papel', password='p')
        cls.sem_equipe = User.objects.create_user('sem_equipe', password='p')
        cls.admin = User.objects.create_user(
            'admin', password='p', is_staff=True)
        MembroEquipe.objects.create(user=cls.membro, equipe=cls.equipe_a)
        MembroEquipe.objects.create(user=cls.colega_a, equipe=cls.equipe_a)
        MembroEquipe.objects.create(user=cls.colega, equipe=cls.equipe_b)
        MembroEquipe.objects.create(user=cls.sem_papel, equipe=cls.equipe_c)

        cls.finalizado = AtividadeRegistro.objects.create(
            projeto=cls.projeto_p, equipe_projeto=cls.ep_a,
            usuario=cls.membro, status=AtividadeRegistro.STATUS_FINALIZADO,
            descricao='Registro finalizado da fatia 63.1')
        cls.rascunho = AtividadeRegistro.objects.create(
            projeto=cls.projeto_p, equipe_projeto=cls.ep_a,
            usuario=cls.membro,
            descricao='Registro rascunho da fatia 63.1')
        cls.excluido = AtividadeRegistro.objects.create(
            projeto=cls.projeto_p, equipe_projeto=cls.ep_a,
            usuario=cls.membro, deleted_at=timezone.now(),
            descricao='Registro excluido da fatia 63.1')
        cls.sub = AtividadeRegistro.objects.create(
            projeto=cls.projeto_s, equipe_projeto=None, usuario=cls.membro,
            status=AtividadeRegistro.STATUS_FINALIZADO,
            descricao='Registro no subprojeto S (sem herança)')

    def setUp(self):
        super().setUp()
        self.media = self._raiz / 'media'
        shutil.rmtree(self.media, ignore_errors=True)
        for pasta in ('fotos', 'fotos/thumbnails', 'listas_presenca',
                      'fotos_bak'):
            (self.media / pasta).mkdir(parents=True, exist_ok=True)
        (self.media / 'fotos_bak' / 'segredo.jpg').write_bytes(
            self.MARCADOR_FOTOS_BAK)
        (self._raiz / 'media_bak').mkdir(exist_ok=True)
        (self._raiz / 'media_bak' / 'segredo.jpg').write_bytes(
            self.MARCADOR_MEDIA_BAK)
        (self._raiz / 'fora').mkdir(exist_ok=True)
        (self._raiz / 'fora' / 'segredo.txt').write_bytes(self.MARCADOR_FORA)
        self.foto_fin, self.lista_fin = self._criar_anexos(
            self.finalizado, 'fin',
            self.MARCADOR_FOTO_FINA, self.MARCADOR_LISTA_FINA)
        self.foto_rasc, self.lista_rasc = self._criar_anexos(
            self.rascunho, 'rasc',
            self.MARCADOR_FOTO_RASC, self.MARCADOR_LISTA_RASC)
        self.foto_exc, self.lista_exc = self._criar_anexos(
            self.excluido, 'exc',
            self.MARCADOR_FOTO_EXCL, self.MARCADOR_LISTA_EXCL)
        self.foto_sub, self.lista_sub = self._criar_anexos(
            self.sub, 'sub',
            self.MARCADOR_FOTO_SUB, self.MARCADOR_LISTA_SUB)

    def _criar_anexos(self, registro, prefixo, marcador_foto, marcador_lista):
        """Foto JPEG (com miniatura gerada no save) + lista PDF no registro.

        O nome da lista tem cauda distintiva além do 20º caractere, porque
        o detalhe exibe `arquivo.name|slice:"20:"`.
        """
        foto = AtividadeRegistroFoto(atividade_registro=registro)
        foto.foto.save(
            f'{prefixo}-foto.jpg',
            ContentFile(_jpeg_com_marcador(marcador_foto)), save=True)
        lista = AtividadeRegistroListaPresenca(atividade_registro=registro)
        lista.arquivo.save(
            f'lista-presenca-{prefixo}-a1b2c3.pdf',
            ContentFile(_pdf_com_marcador(marcador_lista)), save=True)
        return foto, lista

    @staticmethod
    def _ler(resp):
        """Consome `streaming_content` (FileResponse não tem .content).

        Exaurir o iterador FECHA a resposta (wrapper `closeable_iterator`
        do Django); fechar de novo refiriria `request_finished` e fechava
        a conexão de banco dentro do bloco atômico do TestCase.
        """
        dados = b''.join(resp.streaming_content)
        if not resp.closed:
            resp.close()
        return dados
