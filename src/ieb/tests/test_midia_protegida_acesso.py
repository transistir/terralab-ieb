"""Issue #63.1 — autorização e cabeçalhos das rotas /ieb/midia/... (T01–T10, T21).

Fase RED: as rotas não existem, então `reverse()` levanta NoReverseMatch
dentro de cada teste (RED-a). Nenhum símbolo novo é importado no nível
do módulo. Tabela §5 do plano v2.
"""
import os
from pathlib import Path

from django.test import TestCase
from django.urls import reverse

from ieb.models import EquipeProjeto, MembroEquipe

from .midia_fixtures import MidiaFixtureMixin


class MidiaProtegidaAcessoTest(MidiaFixtureMixin, TestCase):
    """Quem acessa cada anexo e quais cabeçalhos cada resposta traz."""

    def _url_foto(self, foto=None):
        return reverse('midia_foto', kwargs={'pk': (foto or self.foto_fin).pk})

    def _url_miniatura(self, foto=None):
        return reverse('midia_foto_miniatura',
                       kwargs={'pk': (foto or self.foto_fin).pk})

    def _url_lista(self, lista=None):
        return reverse('midia_lista_presenca',
                       kwargs={'pk': (lista or self.lista_fin).pk})

    def _urls(self):
        return [self._url_foto(), self._url_miniatura(), self._url_lista()]

    # ─── T01: anônimo → 302 para login, sem bytes, com no-store ───

    def test_anonimo_redireciona_login_sem_bytes(self):
        """T01: GET e HEAD anônimos → 302 para /accounts/login/?next=."""
        for url in self._urls():
            with self.subTest(url=url):
                r = self.client.get(url)
                self.assertEqual(r.status_code, 302)
                self.assertTrue(
                    r['Location'].startswith('/accounts/login/?next='))
                self.assertNotIn(self.MARCADOR_FOTO_FINA, r.content)
                self.assertNotIn(self.MARCADOR_LISTA_FINA, r.content)
                self.assertIn('no-store', r.headers['Cache-Control'])
                self.assertEqual(self.client.head(url).status_code, 302)

    # ─── T02: sem papel no projeto → 403 ───

    def test_sem_papel_e_sem_equipe_403(self):
        """T02: `sem_papel` (equipe C) e `sem_equipe` → 403 nas 3 rotas."""
        for usuario in (self.sem_papel, self.sem_equipe):
            self.client.force_login(usuario)
            for url in self._urls():
                with self.subTest(usuario=usuario.username, url=url):
                    r = self.client.get(url)
                    self.assertEqual(r.status_code, 403)
                    self.assertIn('no-store', r.headers['Cache-Control'])

    # ─── T34 novo: autorização vem ANTES da checagem do arquivo ───

    def test_403_mesmo_com_arquivo_apagado(self):
        """Sem papel + arquivo apagado do disco → 403 (não 404), com no-store."""
        os.unlink(self.foto_fin.foto.path)
        os.unlink(self.lista_fin.arquivo.path)
        self.client.force_login(self.sem_papel)
        for url in self._urls():
            with self.subTest(url=url):
                r = self.client.get(url)
                self.assertEqual(r.status_code, 403)
                self.assertIn('no-store', r.headers['Cache-Control'])

    # ─── T03 / T04: membro recebe bytes e cabeçalhos completos ───

    def test_membro_foto_bytes_e_cabecalhos(self):
        """T03: 200, bytes do disco, inline, XFO, nosniff, no-store+private."""
        self.client.force_login(self.membro)
        r = self.client.get(self._url_foto())
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self._ler(r),
                         Path(self.foto_fin.foto.path).read_bytes())
        self.assertIn('image/jpeg', r.headers['Content-Type'])
        disposicao = r.headers['Content-Disposition']
        self.assertTrue(disposicao.startswith('inline'), disposicao)
        self.assertIn('fin-foto.jpg', disposicao)
        self.assertEqual(r.headers['X-Frame-Options'], 'SAMEORIGIN')
        self.assertEqual(r.headers['X-Content-Type-Options'], 'nosniff')
        cache = r.headers['Cache-Control']
        self.assertIn('no-store', cache)
        self.assertIn('private', cache)
        self.assertNotIn('max-age=3600', cache)

    def test_membro_lista_pdf_bytes_e_cabecalhos(self):
        """T04: lista serve application/pdf inline com no-store."""
        self.client.force_login(self.membro)
        r = self.client.get(self._url_lista())
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self._ler(r),
                         Path(self.lista_fin.arquivo.path).read_bytes())
        self.assertIn('application/pdf', r.headers['Content-Type'])
        self.assertTrue(
            r.headers['Content-Disposition'].startswith('inline'))
        self.assertIn('no-store', r.headers['Cache-Control'])

    # ─── T05: HEAD com os mesmos cabeçalhos e corpo vazio ───

    def test_head_membro(self):
        """T05: HEAD nas 3 rotas → 200, cabeçalhos do GET e corpo vazio."""
        self.client.force_login(self.membro)
        rotas = ((self._url_foto(), 'image/jpeg'),
                 (self._url_miniatura(), 'image/jpeg'),
                 (self._url_lista(), 'application/pdf'))
        for url, tipo in rotas:
            with self.subTest(url=url):
                rget = self.client.get(url)
                self.assertEqual(rget.status_code, 200)
                self.assertIn(tipo, rget.headers['Content-Type'])
                corpo_get = self._ler(rget)
                rhead = self.client.head(url)
                self.assertEqual(rhead.status_code, 200)
                for header in ('Content-Type', 'Content-Disposition',
                               'Cache-Control'):
                    self.assertEqual(rhead.headers[header],
                                     rget.headers[header], header)
                self.assertEqual(self._ler(rhead), b'')
                self.assertTrue(corpo_get)  # GET não vazio (contraste)

    # ─── T06 / T07: anexos ⊆ detalhe por equipe ───

    def test_colega_outra_equipe_mesmo_projeto(self):
        """T06: colega (equipe B) → 200 no finalizado e 403 no rascunho."""
        self.client.force_login(self.colega)
        r = self.client.get(self._url_foto())
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self._ler(r),
                         Path(self.foto_fin.foto.path).read_bytes())
        for url in (self._url_foto(self.foto_rasc),
                    self._url_lista(self.lista_rasc)):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 403)

    def test_colega_mesma_equipe_ve_rascunho(self):
        """T07: colega_a (equipe A do autor) → 200 nos anexos do rascunho."""
        self.client.force_login(self.colega_a)
        casos = ((self._url_foto(self.foto_rasc), self.foto_rasc.foto.path),
                 (self._url_lista(self.lista_rasc),
                  self.lista_rasc.arquivo.path))
        for url, caminho in casos:
            with self.subTest(url=url):
                r = self.client.get(url)
                self.assertEqual(r.status_code, 200)
                self.assertEqual(self._ler(r), Path(caminho).read_bytes())

    # ─── T08: admin sem equipe → 200 ───

    def test_admin_sem_equipe_200(self):
        """T08: admin (is_staff, sem MembroEquipe) → 200 nas anexos."""
        self.client.force_login(self.admin)
        for url in self._urls():
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    # ─── T09: autor que perdeu o vínculo com o projeto ───

    def test_autor_que_perdeu_vinculo_403(self):
        """T09: sem MembroEquipe no projeto → 403 nos anexos; detalhe segue 200.

        (a) MembroEquipe apagada; (b) autor movido para a equipe C (só
        EquipeProjeto em Q). O passe do autor em `user_pode_ver_registro`
        mantém o detalhe do próprio rascunho em 200 (v2 §5, T09).
        """
        urls = (self._url_foto(), self._url_foto(self.foto_rasc),
                self._url_lista())
        url_detalhe = reverse('atividade_registro_detalhe',
                              kwargs={'pk': self.rascunho.pk})
        self.membro.membroequipe.delete()
        self.client.force_login(self.membro)
        for url in urls:
            with self.subTest(vinculo='sem-membro', url=url):
                self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.get(url_detalhe).status_code, 200)
        MembroEquipe.objects.create(user=self.membro, equipe=self.equipe_c)
        for url in urls:
            with self.subTest(vinculo='equipe-c', url=url):
                self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.get(url_detalhe).status_code, 200)

    # ─── T10: registro excluído → 404 até para admin ───

    def test_registro_excluido_404(self):
        """T10: soft delete → 404 nas 3 rotas (pega o _base_manager do FK)."""
        urls = (self._url_foto(self.foto_exc),
                self._url_miniatura(self.foto_exc),
                self._url_lista(self.lista_exc))
        for usuario in (self.admin, self.membro):
            self.client.force_login(usuario)
            for url in urls:
                with self.subTest(usuario=usuario.username, url=url):
                    r = self.client.get(url)
                    self.assertEqual(r.status_code, 404)
                    self.assertIn('no-store', r.headers['Cache-Control'])

    # ─── T21: reautorização a cada requisição (logout e revogação) ───

    def test_reautoriza_apos_logout_e_revogacao(self):
        """T21: no-store + reautorização: logout → 302; EP revogada → 403."""
        url = self._url_foto()
        self.client.force_login(self.membro)
        r = self.client.get(url)
        self.assertEqual(r.status_code, 200)
        self.assertIn('no-store', r.headers['Cache-Control'])
        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.membro)
        self.assertEqual(self.client.get(url).status_code, 200)
        # colega tinha acesso antes da revogação: o 403 seguinte vem
        # da revogação, não de nunca ter tido vínculo
        self.client.force_login(self.colega)
        self.assertEqual(self.client.get(url).status_code, 200)
        EquipeProjeto.objects.filter(
            equipe=self.equipe_b, projeto=self.projeto_p).delete()
        self.assertEqual(self.client.get(url).status_code, 403)
