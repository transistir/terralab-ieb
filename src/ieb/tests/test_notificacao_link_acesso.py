"""Issue #63.2 — rota de entrada do link do aviso (A1–A6 do plano v3 §5-D).

`GET /ieb/atividade/<pk>/acesso/` exige login e papel no projeto
(`user_pode_ver_anexos`) e só redireciona ao detalhe. A URL é literal —
nenhum `reverse` de rota nova na fase RED.
"""
from django.test import TestCase

from .midia_fixtures import MidiaFixtureMixin


class NotificacaoLinkAcessoTest(MidiaFixtureMixin, TestCase):
    """A1–A6: anônimo, sem papel, membro, admin, colega e excluído."""

    def _acessar(self, usuario, registro):
        if usuario is not None:
            self.client.force_login(usuario)
        return self.client.get(
            f'/ieb/atividade/{registro.pk}/acesso/', HTTP_HOST='localhost')

    # ─── A1 ───

    def test_anonimo_vai_para_login_com_next(self):
        """A1: anônimo → 302 para login com next na própria rota."""
        r = self._acessar(None, self.finalizado)
        self.assertEqual(r.status_code, 302)
        self.assertEqual(
            r.url,
            '/accounts/login/?next=/ieb/atividade/'
            f'{self.finalizado.pk}/acesso/')

    # ─── A2 ───

    def test_sem_papel_recebe_403(self):
        """A2: autenticado sem papel no projeto → 403."""
        r = self._acessar(self.sem_papel, self.finalizado)
        self.assertEqual(r.status_code, 403)

    # ─── A3 ───

    def test_membro_e_redirecionado_ao_detalhe(self):
        """A3: membro do projeto → 302 para /ieb/atividade/<pk>/."""
        r = self._acessar(self.membro, self.finalizado)
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r.url, f'/ieb/atividade/{self.finalizado.pk}/')

    # ─── A4 ───

    def test_admin_e_redirecionado_ao_detalhe(self):
        """A4: admin (is_staff) → 302 para o detalhe."""
        r = self._acessar(self.admin, self.finalizado)
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r.url, f'/ieb/atividade/{self.finalizado.pk}/')

    # ─── A5 ───

    def test_colega_de_outra_equipe_no_rascunho_recebe_403(self):
        """A5: colega (equipe B) no rascunho da equipe A → 403."""
        r = self._acessar(self.colega, self.rascunho)
        self.assertEqual(r.status_code, 403)

    # ─── A6 (guarda da 63.1) ───

    def test_excluido_recebe_404_mesmo_com_membro(self):
        """A6: registro excluído → 404 (manager ativo), guarda verde."""
        r = self._acessar(self.membro, self.excluido)
        self.assertEqual(r.status_code, 404)
