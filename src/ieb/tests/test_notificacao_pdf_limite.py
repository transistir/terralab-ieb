"""Issue #63.2 — política de tamanho do PDF (D5 R1–R3: X6, X7, X10–X12).

Integração real; o limite entra por override_settings. Em X10–X12 o
`gerar_pdf` recebe patch no binding real com um invólucro do teste que
chama o gerar_pdf real — e aumenta a página de listas com uma página de
enchimento, para o estouro vir só da página e da mescla.
"""
import contextlib
import logging
from io import BytesIO
from unittest.mock import patch

from django.test import TestCase, override_settings

from ieb.views.helpers_notificacao import notificar_finalizacao
from ieb.views.helpers_utils import gerar_pdf as gerar_pdf_real

from .notificacao_fixtures import (
    MidiaTempMixin,
    NotificacaoFixtureMixin,
    _mensagens,
    _patch_backend,
    anexo_do_autor,
    criar_lista,
    pdf_com_texto,
    png_ruido,
    texto_pdf,
    textos_paginas,
)

LISTA1_TXT = 'LISTA-PDF-7Q3'


def _bloco_pdf_de_imagem(bytes_imagem):
    """PDF (Pillow → pypdf round-trip) de 1 página a partir da imagem."""
    from PIL import Image, ImageOps
    from pypdf import PdfReader, PdfWriter
    img = Image.open(BytesIO(bytes_imagem))
    img.load()
    img = ImageOps.exif_transpose(img).convert('RGB')
    buf = BytesIO()
    img.save(buf, 'PDF',
             resolution=max(72, img.width / 8.27, img.height / 11.69))
    writer = PdfWriter()
    writer.append(PdfReader(BytesIO(buf.getvalue())))
    saida = BytesIO()
    writer.write(saida)
    return saida.getvalue()


@override_settings(DOMAIN='terra.exemplo.org', USE_HTTPS=True,
                   MONITORING_EMAIL='')
class NotificacaoPdfLimiteTest(MidiaTempMixin, NotificacaoFixtureMixin,
                               TestCase):
    """X6, X7, X10–X12: o limite decide só a incorporação das listas."""

    def _notificar(self, limite=None):
        self._zerar_reserva()
        self._finalizar_registro()
        ctx = (override_settings(NOTIFICACAO_LIMITE_PDF_BYTES=limite)
               if limite is not None else contextlib.nullcontext())
        with ctx:
            with _patch_backend() as mock_be:
                resultado = notificar_finalizacao(self.rascunho.pk)
        return resultado, mock_be

    def _criar_cenario_enchimento(self):
        """Listas 1 (PDF) e 2 (PNG) + página de enchimento pré-checada."""
        criar_lista(self.rascunho, 'l1.pdf', pdf_com_texto(LISTA1_TXT))
        bytes_png = png_ruido(200, 150, semente=3)
        criar_lista(self.rascunho, 'l2.png', bytes_png)
        enchimento = _bloco_pdf_de_imagem(png_ruido(1024, 1024, semente=5))
        self.assertGreaterEqual(
            len(enchimento), 5 * len(bytes_png),
            'pré-condição do cenário: enchimento ≥ 5× a lista 2')
        return enchimento

    @contextlib.contextmanager
    def _gerar_pdf_com_enchimento(self, enchimento):
        """Invólucro: página de listas real + página de enchimento (pypdf)."""
        from pypdf import PdfReader, PdfWriter

        def wrapper(template_src, context_dict):
            pdf = gerar_pdf_real(template_src, context_dict)
            if template_src == 'atividade_registro_pdf_listas.html':
                writer = PdfWriter()
                writer.append(PdfReader(BytesIO(pdf)))
                writer.append(PdfReader(BytesIO(enchimento)))
                saida = BytesIO()
                writer.write(saida)
                pdf = saida.getvalue()
            return pdf

        with patch('ieb.views.helpers_notificacao.gerar_pdf',
                   side_effect=wrapper):
            yield

    # ─── X6 ───

    def test_limite_conta_pdf_base(self):
        """X6: lista que caberia sozinha sai quando o base ocupa o limite."""
        bytes_lista = pdf_com_texto('LISTA-X6-T4R')
        criar_lista(self.rascunho, 'l6.pdf', bytes_lista)
        _, mock_be = self._notificar(limite=len(bytes_lista) + 1)
        texto = texto_pdf(anexo_do_autor(mock_be))
        self.assertIn('excede o limite', texto)
        self.assertIn('0 incorporada(s)', texto)

    # ─── X7 ───

    def test_pdf_base_sozinho_acima_do_limite(self):
        """X7: base acima do limite sai igual; página mostra 0 incorporada."""
        criar_lista(self.rascunho, 'l7a.pdf', pdf_com_texto('LISTA-7A'))
        criar_lista(self.rascunho, 'l7b.pdf', pdf_com_texto('LISTA-7B'))
        resultado, mock_be = self._notificar(limite=1)
        self.assertIs(resultado, True)
        anexo = anexo_do_autor(mock_be)
        texto = texto_pdf(anexo)
        self.assertIn('Listas de presença', texto)
        self.assertIn('0 incorporada(s)', texto)
        self.assertIn('2 não incorporada(s)', texto)
        self.assertEqual(texto.count('excede o limite'), 2)
        self.assertGreater(len(anexo), 1)
        self.rascunho.refresh_from_db()
        self.assertIsNotNone(self.rascunho.notificacao_enviada_em)

    # ─── X10 ───

    def test_pagina_e_mescla_estouram_remove_ultima_lista(self):
        """X10: página+mescla estouram → a lista de maior pk sai (2ª vez)."""
        enchimento = self._criar_cenario_enchimento()
        with self._gerar_pdf_com_enchimento(enchimento):
            resultado1, mock_be1 = self._notificar(limite=10 ** 9)
            n = len(anexo_do_autor(mock_be1))
            texto1 = texto_pdf(anexo_do_autor(mock_be1))
        self.assertIn('2 incorporada(s)', texto1)
        self.assertIs(resultado1, True)
        with self._gerar_pdf_com_enchimento(enchimento):
            with self.assertLogs('ieb.views.notificacao_listas',
                                 level='WARNING') as logs:
                _, mock_be2 = self._notificar(limite=n - 1)
        anexo2 = anexo_do_autor(mock_be2)
        texto2 = texto_pdf(anexo2)
        self.assertIn(LISTA1_TXT, texto2)
        self.assertLessEqual(len(anexo2), n - 1)
        self.assertIn('1 incorporada(s)', texto2)
        self.assertIn('1 não incorporada(s)', texto2)
        self.assertIn('excede o limite', texto2)
        autor_msg = [m for m in _mensagens(mock_be2)
                     if m.to == ['autor-notif@ieb.org']][0]
        self.assertIn('1 lista(s) não puderam ser incorporadas',
                      autor_msg.body)
        avisos = [r.getMessage() for r in logs.records
                  if r.levelno == logging.WARNING]
        self.assertEqual(len(avisos), 1)
        self.assertIn('excede_limite', avisos[0])

    # ─── X11 ───

    def test_fronteira_exata_do_limite_final(self):
        """X11: len(anexo) == limite passa; L−1 derruba ao menos uma."""
        enchimento = self._criar_cenario_enchimento()
        tamanhos = []
        with self._gerar_pdf_com_enchimento(enchimento):
            for _ in range(2):
                _, mock_be = self._notificar(limite=10 ** 9)
                tamanhos.append(len(anexo_do_autor(mock_be)))
        self.assertEqual(
            tamanhos[0], tamanhos[1], 'gerador de PDF não determinístico')
        n = tamanhos[0]
        with self._gerar_pdf_com_enchimento(enchimento):
            _, mock_be = self._notificar(limite=n)
            texto_n = texto_pdf(anexo_do_autor(mock_be))
            self.assertEqual(len(anexo_do_autor(mock_be)), n)
            self.assertIn('2 incorporada(s)', texto_n)
            _, mock_be_menos1 = self._notificar(limite=n - 1)
            anexo_menos1 = anexo_do_autor(mock_be_menos1)
            texto_menos1 = texto_pdf(anexo_menos1)
        self.assertLessEqual(len(anexo_menos1), n - 1)
        self.assertNotIn('2 incorporada(s)', texto_menos1)

    # ─── X12 (guarda: R3, verde antes e depois) ───

    def test_sem_listas_anexo_e_exatamente_o_base(self):
        """X12: sem listas, o anexo é byte a byte o retorno do gerar_pdf."""
        for limite in (None, 1):
            with self.subTest(limite=limite):
                self._zerar_reserva()
                reais = []

                def wrapper(template_src, context_dict, reais=reais):
                    pdf = gerar_pdf_real(template_src, context_dict)
                    reais.append(pdf)
                    return pdf

                with patch('ieb.views.helpers_notificacao.gerar_pdf',
                           side_effect=wrapper) as mock_pdf:
                    _, mock_be = self._notificar(limite=limite)
                mock_pdf.assert_called_once()
                self.assertTrue(reais)
                self.assertEqual(anexo_do_autor(mock_be), reais[0])
