"""Issue #63.1 — entrega do arquivo nas rotas /ieb/midia/... (T11–T20).

Fase RED: T11–T17 e T19–T20 quebram com NoReverseMatch (`reverse`) ou
ImportError/ModuleNotFoundError (`ieb.views.midia_protegida`, T17) dentro
de cada teste. T18 é guarda e passa hoje (plano v2 §5).
"""
import errno
import os
from pathlib import Path
from unittest.mock import patch

from django.core.files.base import ContentFile
from django.test import TestCase
from django.urls import reverse

from ieb.models import AtividadeRegistroFoto, AtividadeRegistroListaPresenca

from .midia_fixtures import MidiaFixtureMixin


class MidiaProtegidaArquivoTest(MidiaFixtureMixin, TestCase):
    """Disponibilidade e contenção do arquivo: 404 nunca vaza bytes."""

    def _url_foto(self, foto=None):
        return reverse('midia_foto', kwargs={'pk': (foto or self.foto_fin).pk})

    def _url_miniatura(self, foto=None):
        return reverse('midia_foto_miniatura',
                       kwargs={'pk': (foto or self.foto_fin).pk})

    def _url_lista(self, lista=None):
        return reverse('midia_lista_presenca',
                       kwargs={'pk': (lista or self.lista_fin).pk})

    # ─── T11: inexistente / apagado / campo vazio → 404 ───

    def test_inexistente_vazio_ou_apagado_404(self):
        """T11: pk 999999, arquivo removido e update(arquivo='') → 404."""
        self.client.force_login(self.membro)
        with self.subTest(caso='pk-inexistente'):
            r = self.client.get(
                reverse('midia_foto', kwargs={'pk': 999999}))
            self.assertEqual(r.status_code, 404)
            self.assertIn('no-store', r.headers['Cache-Control'])
        os.unlink(self.foto_fin.foto.path)
        with self.subTest(caso='arquivo-apagado-do-disco'):
            r = self.client.get(self._url_foto())
            self.assertEqual(r.status_code, 404)
            self.assertIn('no-store', r.headers['Cache-Control'])
        AtividadeRegistroFoto.objects.filter(pk=self.foto_fin.pk).update(
            foto='')
        with self.subTest(caso='campo-vazio'):
            r = self.client.get(self._url_foto())
            self.assertEqual(r.status_code, 404)
            self.assertIn('no-store', r.headers['Cache-Control'])

    # ─── T12 / T13: miniatura e fallback para o original ───

    def test_miniatura_existente_servida(self):
        """T12: miniatura serve os bytes da thumbnail, não do original."""
        self.client.force_login(self.membro)
        r = self.client.get(self._url_miniatura())
        self.assertEqual(r.status_code, 200)
        corpo = self._ler(r)
        self.assertEqual(corpo,
                         Path(self.foto_fin.foto_thumbnail.path).read_bytes())
        self.assertNotEqual(corpo,
                            Path(self.foto_fin.foto.path).read_bytes())

    def test_miniatura_vazia_ou_apagada_cai_para_original(self):
        """T13: miniatura vazia ou ausente no disco → 200 com o original."""
        self.client.force_login(self.membro)
        bytes_original = Path(self.foto_fin.foto.path).read_bytes()
        AtividadeRegistroFoto.objects.filter(pk=self.foto_fin.pk).update(
            foto_thumbnail='')
        r = self.client.get(self._url_miniatura())
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self._ler(r), bytes_original)
        with self.subTest(caso='thumbnail-apagado-do-disco'):
            # restaura o nome no banco, senão repetiria o caso campo-vazio;
            # aqui o nome permanece e só o arquivo some do disco
            AtividadeRegistroFoto.objects.filter(pk=self.foto_fin.pk).update(
                foto_thumbnail=self.foto_fin.foto_thumbnail.name)
            os.unlink(self.foto_fin.foto_thumbnail.path)
            r = self.client.get(self._url_miniatura())
            self.assertEqual(r.status_code, 200)
            self.assertEqual(self._ler(r), bytes_original)

    # ─── T14: nome malicioso no banco ───

    def test_nome_malicioso_no_banco_404(self):
        """T14: '../fora/…' e '/etc/passwd' → 404 (não 400), sem marcador."""
        self.client.force_login(self.membro)
        for nome in ('../fora/segredo.txt', '/etc/passwd'):
            with self.subTest(nome=nome):
                AtividadeRegistroFoto.objects.filter(
                    pk=self.foto_fin.pk).update(foto=nome)
                r = self.client.get(self._url_foto())
                self.assertEqual(r.status_code, 404)
                self.assertNotIn(self.MARCADOR_FORA, r.content)

    # ─── T15: symlink para fora de MEDIA_ROOT ───

    def test_symlink_para_fora_404(self):
        """T15: foto = symlink para <raiz>/fora/segredo.txt → 404."""
        self.client.force_login(self.membro)
        link = self.media / 'fotos' / 'link.jpg'
        os.symlink(self._raiz / 'fora' / 'segredo.txt', link)
        AtividadeRegistroFoto.objects.filter(pk=self.foto_fin.pk).update(
            foto='fotos/link.jpg')
        r = self.client.get(self._url_foto())
        self.assertEqual(r.status_code, 404)
        self.assertNotIn(self.MARCADOR_FORA, r.content)

    # ─── T16: contenção por pasta do campo (mata o startswith) ───

    def test_contencao_prefixo_semelhante_404(self):
        """T16: fotos_bak, irmão media_bak e pasta de listas → 404 nos três."""
        self.client.force_login(self.membro)
        casos = (
            ('fotos_bak/segredo.jpg', self.MARCADOR_FOTOS_BAK),
            ('fotos/l.jpg', self.MARCADOR_MEDIA_BAK),
            ('listas_presenca/x.pdf', self.MARCADOR_OUTRA_PASTA),
        )
        alvo = self.foto_fin
        # (b) cria o symlink para o irmão de prefixo semelhante ao MEDIA_ROOT
        os.symlink(self._raiz / 'media_bak' / 'segredo.jpg',
                   self.media / 'fotos' / 'l.jpg')
        # (c) arquivo dentro da pasta de listas, servido como "foto"
        (self.media / 'listas_presenca' / 'x.pdf').write_bytes(
            self.MARCADOR_OUTRA_PASTA)
        for nome, marcador in casos:
            with self.subTest(nome=nome):
                AtividadeRegistroFoto.objects.filter(
                    pk=alvo.pk).update(foto=nome)
                r = self.client.get(self._url_foto(alvo))
                self.assertEqual(r.status_code, 404)
                self.assertNotIn(marcador, r.content)

    # ─── T17: corrida na abertura e não-arquivo regular ───

    def test_corrida_e_nao_regular_404(self):
        """T17: falha na abertura e diretório no lugar → 404, nunca 500."""
        self.client.force_login(self.membro)
        import ieb.views.midia_protegida  # noqa: F401  (RED-a: módulo novo)
        with self.subTest(caso='arquivo-sumiu-entre-checagem-e-abertura'):
            with patch('ieb.views.midia_protegida._abrir_descritor',
                       side_effect=FileNotFoundError(errno.ENOENT, 'sumiu')):
                self.assertEqual(
                    self.client.get(self._url_foto()).status_code, 404)
        with self.subTest(caso='elo-de-symlink-na-corrida'):
            with patch('ieb.views.midia_protegida._abrir_descritor',
                       side_effect=OSError(errno.ELOOP, 'elo')):
                self.assertEqual(
                    self.client.get(self._url_foto()).status_code, 404)
        with self.subTest(caso='diretorio-no-lugar-do-arquivo'):
            (self.media / 'fotos' / 'pasta.jpg').mkdir()
            AtividadeRegistroFoto.objects.filter(
                pk=self.foto_fin.pk).update(foto='fotos/pasta.jpg')
            self.assertEqual(
                self.client.get(self._url_foto()).status_code, 404)

    # ─── T33 novo: OSError em fstat/fdopen → 404, nunca 500 ───

    def test_oserror_em_fstat_ou_fdopen_404(self):
        """OSError em `os.fstat`/`os.fdopen` vira 404 com no-store (o fd
        é fechado uma vez) — nunca 500 sem Cache-Control."""
        self.client.force_login(self.membro)
        import ieb.views.midia_protegida  # noqa: F401  (RED-a: módulo novo)
        casos = (
            ('fstat',
             patch('ieb.views.midia_protegida.os.fstat',
                   side_effect=OSError('fstat falhou'))),
            ('fdopen',
             patch('ieb.views.midia_protegida.os.fdopen',
                   side_effect=OSError('fdopen falhou'))),
        )
        for caso, p in casos:
            with self.subTest(caso=caso), p:
                r = self.client.get(self._url_foto())
                self.assertEqual(r.status_code, 404)
                self.assertIn('no-store', r.headers['Cache-Control'])

    # ─── T18 (guarda): a URL nunca carrega caminho ───

    def test_rotas_nao_aceitam_caminho(self):
        """T18: `..%2F`, `1%2F..%2F2`, `abc` e `/media/%2e%2e/…` → 404."""
        self.client.force_login(self.membro)
        for url in ('/ieb/midia/foto/..%2F..%2Fsettings.py/',
                    '/ieb/midia/foto/1%2F..%2F2/',
                    '/ieb/midia/lista-presenca/abc/',
                    '/media/%2e%2e/src/ieb_project/settings.py'):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 404)

    # ─── T32 novo: encoding (gzip) → attachment + octet-stream ───

    def test_arquivo_com_encoding_vira_attachment(self):
        """`.pdf.gz` e `.jpg.gz` têm encoding 'gzip' no guess_type → não são
        inline mesmo com tipo base em TIPOS_INLINE: attachment + octet-stream."""
        self.client.force_login(self.membro)
        for nome, conteudo in (
                ('x.pdf.gz', b'%PDF-1.4\n%% comprimido'),
                ('x.jpg.gz', b'\xff\xd8\xff\xe0 comprimido')):
            with self.subTest(nome=nome):
                (self.media / 'fotos' / nome).write_bytes(conteudo)
                AtividadeRegistroFoto.objects.filter(
                    pk=self.foto_fin.pk).update(foto=f'fotos/{nome}')
                r = self.client.get(self._url_foto())
                self.assertEqual(r.status_code, 200)
                self.assertEqual(self._ler(r), conteudo)
                self.assertEqual(r.headers['Content-Type'],
                                 'application/octet-stream')
                self.assertTrue(
                    r.headers['Content-Disposition'].startswith('attachment'))
                self.assertIn('no-store', r.headers['Cache-Control'])

    # ─── T19: tipo perigoso vai como attachment ───

    def test_lista_html_svg_vira_attachment(self):
        """T19: .html e .svg → attachment + octet-stream + nosniff."""
        self.client.force_login(self.membro)
        for nome, conteudo in (
                ('x.html', b'<script>alert(1)</script>'),
                ('x.svg',
                 b'<svg xmlns="http://www.w3.org/2000/svg"><script/></svg>')):
            with self.subTest(nome=nome):
                item = AtividadeRegistroListaPresenca(
                    atividade_registro=self.finalizado)
                item.arquivo.save(nome, ContentFile(conteudo), save=True)
                r = self.client.get(
                    reverse('midia_lista_presenca', kwargs={'pk': item.pk}))
                self.assertEqual(r.status_code, 200)
                self.assertEqual(self._ler(r), conteudo)
                self.assertEqual(r.headers['Content-Type'],
                                 'application/octet-stream')
                self.assertTrue(
                    r.headers['Content-Disposition'].startswith('attachment'))
                self.assertEqual(r.headers['X-Content-Type-Options'],
                                 'nosniff')

    # ─── T20: POST → 405 ───

    def test_post_405(self):
        """T20: require_safe → 405 com no-store."""
        self.client.force_login(self.membro)
        r = self.client.post(self._url_foto())
        self.assertEqual(r.status_code, 405)
        self.assertIn('no-store', r.headers['Cache-Control'])
