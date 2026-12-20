"""Issue #63.2 — PDF completo com listas incorporadas (X1–X5, X8, X9).

Integração REAL (xhtml2pdf + pypdf + Pillow): só o EmailBackend é
substituído; `gerar_pdf` real renderiza o relatório e a página de listas.
O anexo do autor é lido com PdfReader e o texto extraído por página.
"""
import logging
import os
from io import BytesIO
from pathlib import Path

from django.test import TestCase, override_settings

from ieb.models import AtividadeRegistroListaPresenca
from ieb.views.helpers_notificacao import notificar_finalizacao

from .notificacao_fixtures import (
    MidiaTempMixin,
    NotificacaoFixtureMixin,
    _mensagens,
    _patch_backend,
    anexo_do_autor,
    criar_foto,
    criar_lista,
    jpeg_solido,
    paginas_pdf,
    pdf_com_texto,
    png_ruido,
    texto_pdf,
    textos_paginas,
)

ARQUIVOS_DA_FATIA = (
    'views/notificacao_politica.py',
    'views/notificacao_listas.py',
    'views/helpers_notificacao.py',
    'views/atividade_detalhe.py',
    'views/__init__.py',
    'urls.py',
    'templates/atividade_registro_pdf.html',
    'templates/atividade_registro_pdf_anexos.html',
    'templates/atividade_registro_pdf_aviso.html',
    'templates/atividade_registro_pdf_listas.html',
)


@override_settings(DOMAIN='terra.exemplo.org', USE_HTTPS=True,
                   MONITORING_EMAIL='')
class NotificacaoPdfListasTest(MidiaTempMixin, NotificacaoFixtureMixin,
                               TestCase):
    """X1–X5 e X8: incorporação, isolamento de falha e guarda de linhas."""

    def _url_acesso(self):
        return ('https://terra.exemplo.org/ieb/atividade/'
                f'{self.rascunho.pk}/acesso/')

    def _notificar(self):
        self._finalizar_registro()
        with _patch_backend() as mock_be:
            resultado = notificar_finalizacao(self.rascunho.pk)
        return resultado, mock_be

    # ─── X1 ───

    def test_pdf_real_com_foto_e_listas_incorporadas(self):
        """X1: foto + lista PDF + lista PNG incorporadas na ordem certa."""
        criar_foto(self.rascunho, 'foto-1.jpg', jpeg_solido())
        criar_lista(self.rascunho, 'lista-1.pdf',
                    pdf_com_texto('LISTA-PDF-7Q3'))
        criar_lista(self.rascunho, 'lista-2.png', png_ruido(400, 300))
        _, mock_be = self._notificar()
        anexo = anexo_do_autor(mock_be)
        textos = textos_paginas(anexo)
        self.assertIn('CONFIDENCIAL', textos[0])
        self.assertIn('LISTA-PDF-7Q3', ' '.join(textos))
        idx_listas = next(i for i, t in enumerate(textos)
                          if 'incorporada(s)' in t)
        idx_marca = next(i for i, t in enumerate(textos)
                         if 'LISTA-PDF-7Q3' in t)
        self.assertGreater(idx_marca, idx_listas)
        self.assertIn('2 incorporada(s)', textos[idx_listas])
        self.assertGreaterEqual(
            sum(len(p.images) for p in paginas_pdf(anexo)), 2)
        self.assertGreaterEqual(len(textos), 4)

    # ─── X2 ───

    def test_aviso_renderizado_no_pdf_real_sem_listas(self):
        """X2: aviso na 1ª página e rodapé em todas; sem página de listas."""
        _, mock_be = self._notificar()
        textos = textos_paginas(anexo_do_autor(mock_be))
        self.assertIn('CONFIDENCIAL', textos[0])
        self.assertIn('Não repasse', textos[0])
        for texto in textos:
            self.assertIn('não repasse', texto)
        self.assertTrue(
            all('Listas de presença' not in t for t in textos))

    # ─── X3 ───

    def test_formato_nao_suportado_e_extensao_mentirosa(self):
        """X3: extensão não prova conteúdo; desconhecido sai, PNG entra."""
        criar_lista(self.rascunho, 'relatorio.html',
                    b'<html><body>FALSO-HTML-3</body></html>')
        criar_lista(self.rascunho, 'foto.jpg',
                    b'<html><body>FALSO-JPG-3</body></html>')
        criar_lista(self.rascunho, 'lista.pdf', png_ruido(200, 150, semente=7))
        _, mock_be = self._notificar()
        anexo = anexo_do_autor(mock_be)
        texto = texto_pdf(anexo)
        self.assertEqual(texto.count('formato não suportado'), 2)
        self.assertIn(self._url_acesso(), texto)
        self.assertGreaterEqual(
            sum(len(p.images) for p in paginas_pdf(anexo)), 1)

    # ─── X4 ───

    def test_pdf_corrompido_e_protegido_isolados(self):
        """X4: PDF quebrado/cifrado ficam de fora; a válida é incorporada."""
        from pypdf import PdfWriter
        lista_quebrada = criar_lista(self.rascunho, 'quebrado.pdf',
                                     b'%PDF-1.4 lixo')
        writer = PdfWriter()
        writer.add_blank_page(width=595, height=842)
        writer.encrypt('usuario', 'dono')
        buf = BytesIO()
        writer.write(buf)
        lista_protegida = criar_lista(self.rascunho, 'protegido.pdf',
                                      buf.getvalue())
        criar_lista(self.rascunho, 'boa.pdf', pdf_com_texto('LISTA-BOA-4K9'))
        with self.assertLogs('ieb.views.notificacao_listas',
                             level='WARNING') as logs:
            _, mock_be = self._notificar()
        texto = texto_pdf(anexo_do_autor(mock_be))
        self.assertIn('LISTA-BOA-4K9', texto)
        self.assertEqual(texto.count('PDF inválido ou protegido'), 2)
        avisos = [r.getMessage() for r in logs.records
                  if r.levelno == logging.WARNING]
        self.assertEqual(len(avisos), 2)
        for aviso, lista_ruim in zip(avisos, (lista_quebrada, lista_protegida)):
            self.assertIn(f'pk={lista_ruim.pk}', aviso)
            self.assertIn('pdf_invalido', aviso)
            self.assertNotIn('.pdf', aviso)

    # ─── X5 ───

    def test_falha_size_e_arquivo_ausente(self):
        """X5: OSError (sumiu) e ValueError (campo vazio) → ilegível."""
        lista = criar_lista(self.rascunho, 'sumiu.pdf', pdf_com_texto('X5'))

        def _campo_vazio():
            AtividadeRegistroListaPresenca.objects.filter(
                pk=lista.pk).update(arquivo='')

        casos = (
            ('arquivo ausente', lambda: os.unlink(lista.arquivo.path)),
            ('campo vazio', _campo_vazio),
        )
        for nome, preparar in casos:
            with self.subTest(caso=nome):
                self._zerar_reserva()
                preparar()
                with self.assertLogs('ieb.views.notificacao_listas',
                                     level='WARNING') as logs:
                    _, mock_be = self._notificar()
                texto = texto_pdf(anexo_do_autor(mock_be))
                self.assertIn('arquivo ilegível', texto)
                self.assertIn('ilegivel', logs.records[0].getMessage())

    # ─── X8 ───

    def test_contagem_de_omitidas_no_pdf_e_no_corpo(self):
        """X8: página mostra totais e o corpo aponta as não incorporadas."""
        criar_lista(self.rascunho, 'boa-8.pdf', pdf_com_texto('LISTA-OK-8M2'))
        criar_lista(self.rascunho, 'anexo.docx', b'PK\x03\x04 docx falso')
        fantasma = criar_lista(self.rascunho, 'fantasma.pdf',
                               pdf_com_texto('X8'))
        os.unlink(fantasma.arquivo.path)
        _, mock_be = self._notificar()
        texto = texto_pdf(anexo_do_autor(mock_be))
        self.assertIn('1 incorporada(s)', texto)
        self.assertIn('2 não incorporada(s)', texto)
        autor_msg = [m for m in _mensagens(mock_be)
                     if m.to == ['autor-notif@ieb.org']][0]
        self.assertIn('2 lista(s) não puderam ser incorporadas',
                      autor_msg.body)
        self.assertIn(self._url_acesso(), autor_msg.body)

    # ─── X9 (guarda de linhas) ───

    def test_arquivos_da_fatia_abaixo_de_400_linhas(self):
        """X9: todo arquivo tocado pela fatia existe e tem < 400 linhas."""
        raiz = Path(__file__).resolve().parents[1]
        problemas = []
        for relativo in ARQUIVOS_DA_FATIA:
            caminho = raiz / relativo
            if not caminho.exists():
                problemas.append(f'{relativo}: não existe')
                continue
            linhas = len(caminho.read_text(encoding='utf-8').splitlines())
            if linhas >= 400:
                problemas.append(f'{relativo}: {linhas} linhas')
        self.assertEqual(problemas, [])
