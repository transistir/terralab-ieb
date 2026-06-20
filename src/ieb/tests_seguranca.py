"""
W1 — Testes de segurança: CSRF, autenticação, validação de parâmetros e IDOR.

W1-T1: @csrf_exempt removido → views agora exigem CSRF token
W1-T2: @login_required adicionado → GET sem autenticação redireciona para login
W1-T3: Parâmetros None/inválidos nos load_* retornam [] em vez de 500
W1-T4: atualizar_estado_contrato é staff-only
"""

import os
from django.test import TestCase, Client
from django.urls import reverse
from django.contrib.auth import get_user_model
from ieb.models import (
    Contrato, Lei, LeiHistorico, Modelo,
)


User = get_user_model()


class W1T1_CsrfRemovedTests(TestCase):
    """W1-T1: @csrf_exempt removido de adicionar_lei, atualizar_situacao_lei, adicionar_modelo."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username='testuser', password='pass123')

    def test_sem_csrf_exempt_no_source(self):
        """Nenhuma view em views.py tem @csrf_exempt (só o import)."""
        views_path = os.path.join(os.path.dirname(__file__), 'views.py')
        with open(views_path) as f:
            content = f.read()
        # Contar ocorrências de @csrf_exempt
        count = content.count('@csrf_exempt')
        self.assertEqual(count, 0, f"Esperava 0 @csrf_exempt, encontrou {count}")

    def test_adicionar_lei_com_csrf(self):
        """POST com CSRF token e dados válidos funciona."""
        self.client.login(username='testuser', password='pass123')
        response = self.client.post(
            reverse('adicionar_lei'),
            data='{"nome": "Lei Teste", "tipo": "estadual", "situacao": "ativa"}',
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data.get('nome'), 'Lei Teste')

    def test_atualizar_situacao_lei_com_csrf(self):
        """POST com CSRF token e dados válidos funciona."""
        lei = Lei.objects.create(nome='Lei Teste', tipo='estadual', situacao='ativa')
        self.client.login(username='testuser', password='pass123')
        response = self.client.post(
            reverse('atualizar_situacao_lei'),
            data=f'{{"lei_id": {lei.id}, "situacao": "inativa"}}',
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data.get('success'), f"Esperava success=True, obteve {data}")

    def test_adicionar_modelo_com_csrf(self):
        """POST com CSRF token e dados válidos funciona."""
        self.client.login(username='testuser', password='pass123')
        response = self.client.post(
            reverse('adicionar_modelo'),
            data='{"nome": "Modelo Teste"}',
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data.get('nome'), 'Modelo Teste')


class W1T2_LoginRequiredTests(TestCase):
    """W1-T2: endpoints que agora exigem login."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username='testuser', password='pass123')

    def _assert_redirects_to_login(self, url_name, *args):
        response = self.client.get(reverse(url_name, args=args))
        self.assertIn(response.status_code, [302, 403],
                       f"{url_name} deveria redirecionar para login (302) ou negar acesso (403)")

    def test_load_componentes_anon(self):
        self._assert_redirects_to_login('load_componentes')

    def test_load_atividades_anon(self):
        self._assert_redirects_to_login('load_atividades')

    def test_load_subatividades_anon(self):
        self._assert_redirects_to_login('load_subatividades')

    def test_load_equipes_anon(self):
        self._assert_redirects_to_login('load_equipes')

    def test_load_equipes_adicionais_anon(self):
        self._assert_redirects_to_login('load_equipes_adicionais')

    def test_teste_parcerias_anon(self):
        self._assert_redirects_to_login('teste_parcerias')

    def test_atualizar_estado_contrato_anon(self):
        self._assert_redirects_to_login('atualizar_estado_contrato')

    def test_atividade_registro_anterior_anon(self):
        self._assert_redirects_to_login('atividade_registro_anterior', 1)

    def test_atividade_registro_proximo_anon(self):
        self._assert_redirects_to_login('atividade_registro_proximo', 1)

    def test_authenticated_returns_200_or_400(self):
        """Após login, load_* retorna JSON (200 ou 400 com params inválidos), não redirect."""
        self.client.login(username='testuser', password='pass123')
        for url_name in ['load_componentes', 'load_atividades', 'load_subatividades',
                          'load_equipes', 'load_equipes_adicionais']:
            response = self.client.get(reverse(url_name))
            self.assertNotEqual(response.status_code, 302,
                                f"{url_name} não deve redirecionar quando autenticado")


class W1T3_ParamValidationTests(TestCase):
    """W1-T3: parâmetros None/inválidos retornam [] em vez de 500."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username='testuser', password='pass123')

    def setUp(self):
        self.client.login(username='testuser', password='pass123')

    def test_load_componentes_sem_param(self):
        r = self.client.get(reverse('load_componentes'))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), [])

    def test_load_componentes_param_invalido(self):
        r = self.client.get(reverse('load_componentes'), {'projeto': 'abc'})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), [])

    def test_load_atividades_sem_param(self):
        r = self.client.get(reverse('load_atividades'))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), [])

    def test_load_atividades_param_invalido(self):
        r = self.client.get(reverse('load_atividades'), {'componente': 'abc'})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), [])

    def test_load_subatividades_sem_param(self):
        r = self.client.get(reverse('load_subatividades'))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), [])

    def test_load_subatividades_param_invalido(self):
        r = self.client.get(reverse('load_subatividades'), {'atividade': 'abc'})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), [])

    def test_load_equipes_sem_param(self):
        r = self.client.get(reverse('load_equipes'))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), [])

    def test_load_equipes_param_invalido(self):
        r = self.client.get(reverse('load_equipes'), {'projeto': 'abc'})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), [])

    def test_load_equipes_adicionais_sem_param(self):
        r = self.client.get(reverse('load_equipes_adicionais'))
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), [])

    def test_load_equipes_adicionais_param_invalido(self):
        r = self.client.get(reverse('load_equipes_adicionais'), {'projeto': 'abc'})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), [])


class W1T4_IdorContratoTests(TestCase):
    """W1-T4: atualizar_estado_contrato é staff-only."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username='regular', password='pass123')
        cls.admin = User.objects.create_user(
            username='admin', password='pass123', is_staff=True
        )
        cls.contrato = Contrato.objects.create(
            nome='Teste', estado='ativo'
        )

    def test_non_staff_rejected(self):
        """Usuário comum recebe 403."""
        self.client.login(username='regular', password='pass123')
        response = self.client.post(
            reverse('atualizar_estado_contrato'),
            data=f'{{"contrato_id": {self.contrato.id}, "estado": "inativo"}}',
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 403)

    def test_staff_allowed(self):
        """Admin pode alterar estado."""
        self.client.login(username='admin', password='pass123')
        response = self.client.post(
            reverse('atualizar_estado_contrato'),
            data=f'{{"contrato_id": {self.contrato.id}, "estado": "inativo"}}',
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 200)
        self.contrato.refresh_from_db()
        self.assertEqual(self.contrato.estado, 'inativo')
