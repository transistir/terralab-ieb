"""Form V2 — email ao finalizar + monitoramento status + admin restore."""

from django.contrib.auth import get_user_model
from django.test import TestCase, Client, override_settings
from django.urls import reverse
from ieb.models import (
    Atividade,
    AtividadeRegistro,
    Componente,
    Projeto,
)
from .helpers import ATIVIDADES_TEST_DATA, _vincular_usuario_equipe


class EmailFinalizarA1Test(TestCase):
    """T7 — A1 v2 (2026-06-10): email ao finalizar vai para email_organizacao + MONITORING_EMAIL."""

    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command
        import tempfile, json
        cls._tmp = tempfile.NamedTemporaryFile('w', delete=False, suffix='.json')
        json.dump(ATIVIDADES_TEST_DATA, cls._tmp)
        cls._tmp.close()
        call_command('setup_dados_dev_danida', json=cls._tmp.name, verbosity=0)
        User = get_user_model()
        cls.user, _ = User.objects.get_or_create(
            username='email-user',
            defaults={'is_active': True, 'email': 'user-email@ieb.org'})
        cls.user.set_password('x'); cls.user.save()
        _vincular_usuario_equipe(cls.user)

    @classmethod
    def tearDownClass(cls):
        import os
        try:
            os.unlink(cls._tmp.name)
        except FileNotFoundError:
            pass
        super().tearDownClass()

    def setUp(self):
        from django.test import Client
        self.client = Client(enforce_csrf_checks=False)
        self.projeto = Projeto.objects.first()
        self.comp = Componente.objects.filter(projeto=self.projeto).first()
        self.atv = Atividade.objects.filter(componente__projeto=self.projeto).first()

    def test_autor_recebe_completo_e_email_digitado_recebe_restrito(self):
        """T7 (63.2): autor com e-mail recebe o PDF completo; digitado e
        monitor recebem o aviso institucional sem anexo (3 mensagens)."""
        from django.test import override_settings
        from ieb.tests.notificacao_fixtures import (
            _mensagens, _patch_envio, aviso_esperado,
        )

        with _patch_envio() as (mock_pdf, mock_be):
            with override_settings(DOMAIN='terra.exemplo.org',
                                   USE_HTTPS=True,
                                   MONITORING_EMAIL='monitor@ieb.org'):
                payload = {
                    'projeto': str(self.projeto.pk),
                    'componente': str(self.comp.pk),
                    'atividade': str(self.atv.pk),
                    'data_inicio': '2026-01-01',
                    'data_final': '2026-01-10',
                    'descricao': 'r-fin com descricao longa suficiente para passar validacao de oitenta caracteres exigida.',
                    'local': 'L',
                    'email_organizacao': 'org@parceiro.org',
                    'submit_action': 'finalizar',
                }
                self.client.force_login(self.user)
                with self.captureOnCommitCallbacks(execute=True):
                    r = self.client.post(
                        reverse('atividade_registro_v2'),
                        data=payload, HTTP_HOST='localhost',
                    )
        self.assertEqual(r.status_code, 302)
        novo = AtividadeRegistro.objects.latest('pk')
        url = f'https://terra.exemplo.org/ieb/atividade/{novo.pk}/acesso/'
        mensagens = _mensagens(mock_be)
        self.assertEqual(len(mensagens), 3)
        autor = mensagens[0]
        self.assertEqual(autor.to, ['user-email@ieb.org'])
        self.assertEqual(len(autor.attachments), 1)
        for msg in mensagens[1:]:
            self.assertEqual(msg.attachments, [])
            self.assertEqual(msg.body, aviso_esperado(novo.pk, url))
        self.assertEqual(mensagens[1].to, ['org@parceiro.org'])
        self.assertEqual(mensagens[2].to, ['monitor@ieb.org'])

    def test_rascunho_nao_envia_email(self):
        """T7: salvar_rascunho NÃO envia email (T3 + T7).

        Issue #68: o alvo do patch passa a ser o binding novo
        (helpers_notificacao) e o POST é envolvido em
        captureOnCommitCallbacks para executar callbacks de on_commit.
        """
        from unittest.mock import patch
        with patch(
            'ieb.views.helpers_notificacao.enviar_email_notificacao'
        ) as mock_email:
            payload = {
                'projeto': str(self.projeto.pk),
                'submit_action': 'salvar_rascunho',
            }
            self.client.force_login(self.user)
            with self.captureOnCommitCallbacks(execute=True):
                r = self.client.post(
                    reverse('atividade_registro_v2'),
                    data=payload, HTTP_HOST='localhost',
                )
            mock_email.assert_not_called()


class A1MonitoramentoStatusColumnTest(TestCase):
    """Cobre a coluna Status + filtro em /ieb/monitoramento/registros/."""

    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command
        import tempfile, json
        cls._tmp = tempfile.NamedTemporaryFile('w', delete=False, suffix='.json')
        json.dump(ATIVIDADES_TEST_DATA, cls._tmp)
        cls._tmp.close()
        call_command('setup_dados_dev_danida', json=cls._tmp.name, verbosity=0)
        User = get_user_model()
        cls.user, _ = User.objects.get_or_create(
            username='autor-mon', defaults={'is_active': True})
        cls.user.set_password('x'); cls.user.save()

    @classmethod
    def tearDownClass(cls):
        import os
        try:
            os.unlink(cls._tmp.name)
        except FileNotFoundError:
            pass
        super().tearDownClass()

    def setUp(self):
        from django.test import Client
        self.client = Client(enforce_csrf_checks=False)
        self.client.force_login(self.user)
        self.projeto = Projeto.objects.first()
        self.comp = Componente.objects.filter(projeto=self.projeto).first()
        self.atv = Atividade.objects.filter(componente__projeto=self.projeto).first()

    def _criar(self, desc, status='rascunho'):
        r = AtividadeRegistro.objects.create(
            projeto=self.projeto, componente=self.comp, atividade=self.atv,
            data_inicio='2026-01-01', data_final='2026-01-10',
            descricao=desc, local='L', usuario=self.user,
        )
        if status == 'finalizado':
            r.finalizar()
        return r

    def test_listagem_mostra_coluna_status(self):
        self._criar('r1', status='finalizado')
        self._criar('r2', status='rascunho')
        r = self.client.get(reverse('monitoramento_registros'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        self.assertIn(b'Finalizado', r.content)
        self.assertIn(b'Rascunho', r.content)

    def test_filtro_status_rascunho(self):
        self._criar('r1', status='finalizado')
        self._criar('r2', status='rascunho')
        r = self.client.get(
            reverse('monitoramento_registros'),
            {'status': 'rascunho'},
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.context['registros'].count(), 1)
        self.assertEqual(r.context['registros'].first().descricao, 'r2')

    def test_deletados_nao_aparecem(self):
        r = self._criar('r1', status='rascunho')
        r.soft_delete()
        resp = self.client.get(
            reverse('monitoramento_registros'),
            HTTP_HOST='localhost',
        )
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context['registros'].count(), 0)


class A1AdminRestoreActionTest(TestCase):
    """Cobre a action `restore_selected` do admin."""

    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command
        import tempfile, json
        cls._tmp = tempfile.NamedTemporaryFile('w', delete=False, suffix='.json')
        json.dump(ATIVIDADES_TEST_DATA, cls._tmp)
        cls._tmp.close()
        call_command('setup_dados_dev_danida', json=cls._tmp.name, verbosity=0)

    @classmethod
    def tearDownClass(cls):
        import os
        try:
            os.unlink(cls._tmp.name)
        except FileNotFoundError:
            pass
        super().tearDownClass()

    def test_admin_get_queryset_inclui_deletados(self):
        from ieb.admin import AtividadeRegistroAdmin
        projeto = Projeto.objects.first()
        comp = Componente.objects.filter(projeto=projeto).first()
        atv = Atividade.objects.filter(componente__projeto=projeto).first()
        User = get_user_model()
        user = User.objects.create_user(username='admin-test', is_active=True, is_staff=True, password='x')
        ativo = AtividadeRegistro.objects.create(
            projeto=projeto, componente=comp, atividade=atv,
            data_inicio='2026-01-01', data_final='2026-01-10',
            descricao='ativo', local='L',
        )
        deletado = AtividadeRegistro.objects.create(
            projeto=projeto, componente=comp, atividade=atv,
            data_inicio='2026-01-01', data_final='2026-01-10',
            descricao='deletado', local='L',
        )
        deletado.soft_delete()

        from django.test import RequestFactory
        from django.contrib.admin.sites import AdminSite
        factory = RequestFactory()
        request = factory.get('/admin/')
        request.user = user
        admin_inst = AtividadeRegistroAdmin(AtividadeRegistro, AdminSite())
        qs = admin_inst.get_queryset(request)
        self.assertIn(ativo, qs)
        self.assertIn(deletado, qs)

    def test_admin_get_queryset_select_related_usuario_organizacao(self):
        from django.contrib.admin.sites import AdminSite
        from django.test import RequestFactory
        from ieb.admin import AtividadeRegistroAdmin

        User = get_user_model()
        user = User.objects.create_user(username='admin-select-related', is_active=True, is_staff=True, password='x')
        request = RequestFactory().get('/admin/')
        request.user = user
        admin_inst = AtividadeRegistroAdmin(AtividadeRegistro, AdminSite())

        qs = admin_inst.get_queryset(request)
        select_related = qs.query.select_related
        self.assertIn('usuario', select_related)
        self.assertIn('membroequipe', select_related['usuario'])
        self.assertIn('equipe', select_related['usuario']['membroequipe'])
        self.assertIn('instituicao', select_related['usuario']['membroequipe']['equipe'])
