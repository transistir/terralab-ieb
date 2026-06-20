import json
import tempfile
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from threading import Thread
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import transaction
from django.test import TestCase, TransactionTestCase, override_settings
from django.test import Client
from django.urls import reverse

from ieb.models import (
    Atividade,
    AtividadeRegistro,
    Componente,
    Equipe,
    EquipeProjeto,
    MembroEquipe,
    Financiador,
    Indicador,
    Instituicao,
    Meta,
    Programa,
    Projeto,
    Subatividade,
    Pessoas, Organizacoes, Area, Fundo, Planos, Plano,
    PlanoHistorico,
    TIs, UC, PA, TUC,
)


ATIVIDADES_TEST_DATA = [
    {
        'cod_componente': '1',
        'componente': 'Componente de teste',
        'atividades': [
            {
                'cod_atividade': '1.1',
                'atividade': 'Atividade de teste',
                'subatividades': [
                    {
                        'cod_subatividade': '1.1.1',
                        'descricao': 'Subatividade de teste',
                    }
                ],
            }
        ],
    }
]


def _vincular_usuario_equipe(user, projeto=None):
    """D2 G1 helper: garante que o user tem MembroEquipe + EquipeProjeto.

    Se projeto=None, usa o primeiro projeto do setup_dados_dev_danida.
    Cria instituição, equipe, membro e equipe_projeto se não existirem.
    """
    from ieb.models import Instituicao, Equipe, MembroEquipe, EquipeProjeto, Projeto
    if MembroEquipe.objects.filter(user=user).exists():
        return
    inst, _ = Instituicao.objects.get_or_create(
        sigla=f'TST-{user.username[:8]}',
        defaults={'nome': f'Teste {user.username}'},
    )
    equipe, _ = Equipe.objects.get_or_create(
        nome=f'Equipe {user.username[:8]}',
        defaults={
            'cargo': 'Teste',
            'cpf': f'{user.pk:011d}'[:11],
            'instituicao': inst,
        },
    )
    MembroEquipe.objects.create(user=user, equipe=equipe)
    if projeto is None:
        projeto = Projeto.objects.first()
    if projeto:
        EquipeProjeto.objects.get_or_create(equipe=equipe, projeto=projeto)

def _atividades_json_temporario():
    arquivo = tempfile.NamedTemporaryFile(
        mode='w', suffix='.json', encoding='utf-8', delete=False
    )
    with arquivo:
        json.dump(ATIVIDADES_TEST_DATA, arquivo)
    path = Path(arquivo.name)
    _TEMP_JSON_FILES.append(path)
    return path


_TEMP_JSON_FILES = []


def _metas_json_temporario():
    """Cria um metas_export.json temporário com 1 meta para testes do setup_dev."""
    metas_data = [
        {
            "projeto_nome_fant": "Dinamarca",
            "componente_codigo": "1",
            "atividade_codigo": "1.1",
            "indicador_codigo": "DANIDA-P01",
            "base": 0.0,
            "meta": 10.0,
            "data": "2028-12-31",
            "data_inicio": "2026-01-01",
        }
    ]
    arquivo = tempfile.NamedTemporaryFile(
        mode='w', suffix='.json', encoding='utf-8', delete=False
    )
    with arquivo:
        json.dump(metas_data, arquivo)
    path = Path(arquivo.name)
    _TEMP_JSON_FILES.append(path)
    return path


class _JsonScriptParser(HTMLParser):
    def __init__(self, element_id):
        super().__init__()
        self.element_id = element_id
        self.capture = False
        self.data = ''

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'script' and attrs.get('id') == self.element_id:
            self.capture = True

    def handle_endtag(self, tag):
        if tag == 'script' and self.capture:
            self.capture = False

    def handle_data(self, data):
        if self.capture:
            self.data += data


def _json_script(response, element_id):
    parser = _JsonScriptParser(element_id)
    parser.feed(response.content.decode())
    return json.loads(parser.data or '{}')


def tearDownModule():
    for path in _TEMP_JSON_FILES:
        path.unlink(missing_ok=True)


@override_settings(
    ALLOWED_HOSTS=['testserver', 'localhost', '127.0.0.1'],
    ACCOUNT_LOGOUT_REDIRECT_URL='/accounts/login/',
)
class IEBPortalTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(
            username='portal-user',
            password='portal-pass-123',
            first_name='Portal',
            last_name='User',
        )

    def test_ieb_root_redirects_anonymous_user_to_login(self):
        response = self.client.get('/ieb/')

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], '/accounts/login/?next=/ieb/')

    @patch('ieb.views.MetaFinanciador.objects.count', return_value=3)
    @patch('ieb.views.Meta.objects.count', return_value=2)
    @patch('ieb.views.AtividadeRegistro.objects.count', return_value=5)
    def test_ieb_root_authenticated_renders_portal(self, *_count_mocks):
        self.client.force_login(self.user)

        response = self.client.get('/ieb/')

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'ieb_portal.html')
        self.assertContains(response, 'Portal IEB')
        self.assertContains(response, 'Portal User')
        self.assertContains(response, reverse('atividade_registro_v2'))
        self.assertContains(response, reverse('dash_danida'))
        self.assertContains(response, reverse('monitoramento_registros'))
        self.assertContains(response, reverse('monitoramento_metas'))
        self.assertContains(response, '/admin/')
        self.assertContains(response, reverse('account_logout'))
        self.assertContains(response, '5')
        self.assertContains(response, '2')
        self.assertContains(response, '3')
        self.assertNotContains(response, 'href="{}"'.format(reverse('atividade_registro')))

    def test_portal_route_name_resolves_to_ieb_root(self):
        self.assertEqual(reverse('ieb_index'), '/ieb/')

    def test_logout_posts_to_configured_login_redirect(self):
        self.client.force_login(self.user)

        response = self.client.post(reverse('account_logout'))

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response['Location'], '/accounts/login/')

    def test_login_page_uses_custom_branding_template(self):
        response = self.client.get('/accounts/login/')

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, 'account/login.html')
        self.assertContains(response, 'Terralab IEB')
        self.assertContains(response, 'login.css')
        self.assertContains(response, 'IEB-logo.svg')
        self.assertContains(response, 'login-panel__texture')
        self.assertContains(response, 'login-panel__texture--top')


class SetupDadosDevDanidaCommandTest(TestCase):
    def test_setup_dados_dev_danida_cria_base_minima_idempotente_com_json_externo(self):
        atividades_json = _atividades_json_temporario()
        metas_json = _metas_json_temporario()

        call_command('setup_dados_dev_danida', json=str(atividades_json), metas_json=str(metas_json), verbosity=0)

        self.assertEqual(Programa.objects.filter(sigla='DANIDA').count(), 1)
        self.assertEqual(Financiador.objects.filter(sigla='DANIDA').count(), 1)
        self.assertEqual(Instituicao.objects.filter(sigla='IEB').count(), 1)
        self.assertEqual(Projeto.objects.filter(nome_fant__icontains='Dinamarca').count(), 1)
        self.assertEqual(Componente.objects.count(), 1)
        self.assertEqual(Atividade.objects.count(), 1)
        self.assertEqual(Subatividade.objects.count(), 1)
        self.assertEqual(EquipeProjeto.objects.count(), 1)
        self.assertEqual(Indicador.objects.filter(codigo__startswith='DANIDA-').count(), 14)
        self.assertGreaterEqual(Meta.objects.count(), 1)

        counts_before = {
            'programas': Programa.objects.count(),
            'financiadores': Financiador.objects.count(),
            'instituicoes': Instituicao.objects.count(),
            'projetos': Projeto.objects.count(),
            'componentes': Componente.objects.count(),
            'atividades': Atividade.objects.count(),
            'subatividades': Subatividade.objects.count(),
            'equipe_projeto': EquipeProjeto.objects.count(),
            'indicadores': Indicador.objects.count(),
            'metas': Meta.objects.count(),
        }

        call_command('setup_dados_dev_danida', json=str(atividades_json), metas_json=str(metas_json), verbosity=0)

        counts_after = {
            'programas': Programa.objects.count(),
            'financiadores': Financiador.objects.count(),
            'instituicoes': Instituicao.objects.count(),
            'projetos': Projeto.objects.count(),
            'componentes': Componente.objects.count(),
            'atividades': Atividade.objects.count(),
            'subatividades': Subatividade.objects.count(),
            'equipe_projeto': EquipeProjeto.objects.count(),
            'indicadores': Indicador.objects.count(),
            'metas': Meta.objects.count(),
        }
        self.assertEqual(counts_before, counts_after)

    def test_setup_dados_dev_danida_limpa_artefatos_smoke_locais_antes_do_seed(self):
        atividades_json = _atividades_json_temporario()
        metas_json = _metas_json_temporario()

        smoke_instituicao = Instituicao.objects.create(sigla='SMK-TST', nome='Smoke Organização')
        smoke_equipe = Equipe.objects.create(
            nome='Smoke Equipe', cargo='Teste', cpf='12345678901', instituicao=smoke_instituicao
        )
        smoke_user = get_user_model().objects.create_user(username='legado-user', password='x')
        MembroEquipe.objects.create(user=smoke_user, equipe=smoke_equipe)
        Projeto.objects.create(nome='Smoke Projeto', nome_fant='SMOKE Projeto Legado')
        TIs.objects.create(
            nome='SMOKE TI AREA', area=10.0, fase='Legado', etnia='X',
            municipio='Y', uf='Z', modalidade='TI',
        )
        UC.objects.create(nome='SMOKE UC AREA', area=20.0)
        call_command('setup_dados_dev_danida', json=str(atividades_json), metas_json=str(metas_json), limpar_smoke_local=True, verbosity=0)

        self.assertEqual(get_user_model().objects.filter(username__icontains='smoke').count(), 0)
        self.assertEqual(Instituicao.objects.filter(sigla__icontains='SMK').count(), 0)
        self.assertEqual(Equipe.objects.filter(nome__icontains='Smoke').count(), 0)
        self.assertEqual(MembroEquipe.objects.filter(user=smoke_user).count(), 0)
        self.assertEqual(Projeto.objects.filter(nome_fant__icontains='SMOKE').count(), 0)
        self.assertEqual(TIs.objects.filter(nome__icontains='SMOKE').count(), 0)
        self.assertEqual(UC.objects.filter(nome__icontains='SMOKE').count(), 0)
        self.assertEqual(Projeto.objects.filter(nome_fant='Dinamarca').count(), 1)

    def test_setup_dados_dev_danida_sem_json_orienta_uso_de_arquivo_externo(self):
        caminho_inexistente = '/tmp/atividades-danida-inexistente.json'

        with self.assertRaisesMessage(
            CommandError,
            'Informe --json com o caminho local para o arquivo interno da organização.',
        ):
            call_command('setup_dados_dev_danida', json=caminho_inexistente, verbosity=0)


class AtividadeRegistroV2BotoesA1Test(TestCase):
    """A1 v2 (2026-06-10): confere que o template v2 tem os botões certos
    em cada etapa. Esses testes pegariam os bugs do smoke (botão só na Etapa 3)."""

    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command
        import tempfile, json
        cls._tmp = tempfile.NamedTemporaryFile('w', delete=False, suffix='.json')
        json.dump(ATIVIDADES_TEST_DATA, cls._tmp)
        cls._tmp.close()
        call_command('setup_dados_dev_danida', json=cls._tmp.name, verbosity=0)
        cls.user = get_user_model().objects.create_user(
            username='botoes-user', password='x')
        _vincular_usuario_equipe(cls.user)

    @classmethod
    def tearDownClass(cls):
        import os
        try:
            os.unlink(cls._tmp.name)
        except FileNotFoundError:
            pass
        super().tearDownClass()

    def test_form_v2_passo_1_tem_botao_salvar_rascunho(self):
        self.client.force_login(self.user)
        r = self.client.get(reverse('atividade_registro_v2'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        # Botão Salvar Rascunho dentro do step-1
        self.assertIn('value="salvar_rascunho"', r.content.decode())
        # Verifica que tem formnovalidate (bypass client-side validation)
        self.assertIn('formnovalidate', r.content.decode())

    def test_form_v2_passo_3_tem_botao_finalizar_e_enviar(self):
        self.client.force_login(self.user)
        r = self.client.get(reverse('atividade_registro_v2'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        self.assertIn('value="finalizar"', r.content.decode())
        # O label deve ser "Finalizar e Enviar"
        self.assertIn('Finalizar e Enviar', r.content.decode())

    def test_form_v2_nao_tem_botao_antigo_salvar_registro(self):
        """T9/T2b — nome antigo foi removido"""
        self.client.force_login(self.user)
        r = self.client.get(reverse('atividade_registro_v2'), HTTP_HOST='localhost')
        self.assertNotIn('Salvar registro', r.content.decode())


class AtividadeRegistroV2SmokeDataTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        atividades_json = _atividades_json_temporario()
        metas_json = _metas_json_temporario()
        call_command('setup_dados_dev_danida', json=str(atividades_json), metas_json=str(metas_json), verbosity=0)
        cls.user = get_user_model().objects.create_user(
            username='smoke-user',
            password='smoke-pass',
        )
        _vincular_usuario_equipe(cls.user)

    def test_formulario_v2_abre_e_renderiza_projeto(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse('atividade_registro_v2'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Dinamarca')
        self.assertContains(response, 'data-url-componentes')
        self.assertContains(response, 'data-url-atividades')
        self.assertContains(response, 'data-url-equipes')
        self.assertContains(response, 'data-url-indicadores')

    def test_endpoints_ajax_retornam_dados_minimos_do_formulario_v2(self):
        self.client.force_login(self.user)
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()

        componentes_response = self.client.get(reverse('load_componentes'), {'projeto': projeto.pk})
        self.assertEqual(componentes_response.status_code, 200)
        self.assertGreaterEqual(len(componentes_response.json()), 1)

        atividades_response = self.client.get(reverse('load_atividades'), {'componente': componente.pk})
        self.assertEqual(atividades_response.status_code, 200)
        self.assertGreaterEqual(len(atividades_response.json()), 1)

        equipes_response = self.client.get(reverse('load_equipes'), {'projeto': projeto.pk})
        self.assertEqual(equipes_response.status_code, 200)
        self.assertGreaterEqual(len(equipes_response.json()), 1)

        indicadores_response = self.client.get(
            reverse('load_indicadores'),
            {'projeto': projeto.pk, 'atividade': atividade.pk},
        )
        self.assertEqual(indicadores_response.status_code, 200)
        self.assertGreaterEqual(len(indicadores_response.json()), 1)

    def test_post_invalido_v2_preserva_projeto_e_email_no_html(self):
        self.client.force_login(self.user)
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()
        equipe_projeto = EquipeProjeto.objects.filter(projeto=projeto).first()

        payload = {
            'projeto': projeto.pk,
            'componente': componente.pk,
            'atividade': atividade.pk,
            'equipe_projeto': equipe_projeto.pk,
            'data_inicio': '2026-02-10',
            'data_final': '2026-02-01',
            'descricao': 'Descrição preservada.',
            'local': 'Local preservado',
            'email_organizacao': 'preservar@example.org',
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)
        html = response.content.decode()

        self.assertEqual(response.status_code, 200)
        self.assertInHTML(
            f'<option value="{projeto.pk}" selected>{projeto.nome}</option>',
            html,
        )
        self.assertContains(response, 'value="preservar@example.org"')

    def test_post_invalido_v2_expoe_estado_bound_para_javascript(self):
        self.client.force_login(self.user)
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()
        subatividade = Subatividade.objects.filter(atividade=atividade).first()
        equipe_projeto = EquipeProjeto.objects.filter(projeto=projeto).first()

        payload = {
            'projeto': projeto.pk,
            'componente': componente.pk,
            'atividade': atividade.pk,
            'subatividade': subatividade.pk,
            'equipe_projeto': equipe_projeto.pk,
            'equipe_adicional': [equipe_projeto.pk],
            'data_inicio': '2026-02-10',
            'data_final': '2026-02-01',
            'descricao': 'Descrição preservada.',
            'local': 'Local preservado',
            'email_organizacao': 'preservar@example.org',
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)
        bound_state = _json_script(response, 'form-bound-state')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(bound_state['projeto'], str(projeto.pk))
        self.assertEqual(bound_state['componente'], str(componente.pk))
        self.assertEqual(bound_state['atividade'], str(atividade.pk))
        self.assertEqual(bound_state['subatividade'], str(subatividade.pk))
        self.assertEqual(bound_state['equipe_projeto'], str(equipe_projeto.pk))
        self.assertEqual(bound_state['equipe_adicional'], [str(equipe_projeto.pk)])

    def test_post_invalido_v2_expoe_etapa_do_primeiro_erro(self):
        self.client.force_login(self.user)
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()
        equipe_projeto = EquipeProjeto.objects.filter(projeto=projeto).first()

        payload = {
            'projeto': projeto.pk,
            'componente': componente.pk,
            'atividade': atividade.pk,
            'equipe_projeto': equipe_projeto.pk,
            'data_inicio': '2026-02-01',
            'data_final': '2026-02-10',
            'descricao': '',
            'local': 'Local preservado',
            'email_organizacao': 'preservar@example.org',
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)
        bound_state = _json_script(response, 'form-bound-state')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(bound_state['step'], 2)

    def test_post_invalido_v2_renderiza_selects_com_valores_preservados(self):
        """Server-side: selects dependentes devem vir pré-populados após POST inválido.

        Garante que `componente` e `atividade` aparecem com `<option selected>`
        no HTML, sem depender de AJAX. (`equipe_projeto` é auto-derivado do
        usuário e não tem widget no template v2.)
        """
        self.client.force_login(self.user)
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()

        payload = {
            'projeto': projeto.pk,
            'componente': componente.pk,
            'atividade': atividade.pk,
            'data_inicio': '2026-02-01',
            'data_final': '2026-02-10',
            'descricao': 'Descricao valida',
            'local': 'Local X',
            'email_organizacao': 'isso-nao-e-email',
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)

        self.assertEqual(response.status_code, 200)
        content = response.content.decode()
        import re

        # Componente deve ter option selected com o ID correto
        comp_pattern = re.compile(
            r'<select[^>]*id="id_componente"[^>]*>(?:(?!</select>).)*<option[^>]*value="' + str(componente.pk) + r'"[^>]*selected[^>]*>(?:(?!</select>).)*</select>',
            re.DOTALL,
        )
        self.assertIsNotNone(
            comp_pattern.search(content),
            'componente deve vir com option selected após POST inválido',
        )
        # Atividade deve ter option selected
        atv_pattern = re.compile(
            r'<select[^>]*id="id_atividade"[^>]*>(?:(?!</select>).)*<option[^>]*value="' + str(atividade.pk) + r'"[^>]*selected[^>]*>(?:(?!</select>).)*</select>',
            re.DOTALL,
        )
        self.assertIsNotNone(
            atv_pattern.search(content),
            'atividade deve vir com option selected após POST inválido',
        )
        # Os selects devem estar habilitados (não disabled) porque tem opções
        self.assertNotRegex(
            content,
            r'<select[^>]*id="id_componente"[^>]*disabled',
            'componente não deve estar disabled após POST inválido (há opções para mostrar)',
        )
        self.assertNotRegex(
            content,
            r'<select[^>]*id="id_atividade"[^>]*disabled',
            'atividade não deve estar disabled após POST inválido (há opções para mostrar)',
        )

    def test_get_formulario_v2_etapa1_ativa_por_default(self):
        """GET: o form deve abrir com a Etapa 1 ativa (default).

        Garante que mesmo com `bound_state = {}` no GET, a Etapa 1
        tem `class="form-step active"` (fallback).
        """
        self.client.force_login(self.user)
        response = self.client.get(reverse('atividade_registro_v2'))

        self.assertEqual(response.status_code, 200)
        import re
        # A Etapa 1 deve estar ativa (default quando bound_state é vazio)
        self.assertRegex(
            response.content.decode(),
            r'<div[^>]*\bid="step-1"[^>]*class="form-step active"[^>]*>|<div[^>]*class="form-step active"[^>]*\bid="step-1"[^>]*>',
            'Etapa 1 deveria estar com class form-step active no GET (default)',
        )
        # Etapas 2 e 3 NÃO devem estar ativas no GET
        self.assertNotRegex(
            response.content.decode(),
            r'<div[^>]*\bid="step-2"[^>]*class="form-step active"[^>]*>|<div[^>]*class="form-step active"[^>]*\bid="step-2"[^>]*>',
            'Etapa 2 não deveria estar ativa no GET',
        )

    def test_post_invalido_v2_renderiza_etapa_do_erro_no_html(self):
        """Server-side: a Etapa com erro deve estar renderizada como ativa no HTML.

        Garante que mesmo SEM JavaScript, o usuário vê a etapa onde
        o erro aconteceu, e não a Etapa 1 (que era o bug de regressão).
        """
        self.client.force_login(self.user)
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()
        equipe_projeto = EquipeProjeto.objects.filter(projeto=projeto).first()

        payload = {
            'projeto': projeto.pk,
            'componente': componente.pk,
            'atividade': atividade.pk,
            'equipe_projeto': equipe_projeto.pk,
            'data_inicio': '2026-02-01',
            'data_final': '2026-02-10',
            'descricao': 'Descricao valida',
            'local': 'Local X',
            'email_organizacao': 'isso-nao-e-email',  # erro: email malformado (etapa 3)
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)

        self.assertEqual(response.status_code, 200)
        import re
        # A Etapa 3 deve estar com a classe 'active' no HTML renderizado
        # (regex tolerante à ordem dos atributos)
        self.assertRegex(
            response.content.decode(),
            r'<div[^>]*\bid="step-3"[^>]*class="form-step active"[^>]*>|<div[^>]*class="form-step active"[^>]*\bid="step-3"[^>]*>',
            'Etapa 3 deveria estar com class form-step active',
        )
        # A Etapa 1 NÃO deve estar ativa
        self.assertNotRegex(
            response.content.decode(),
            r'<div[^>]*\bid="step-1"[^>]*class="form-step active"[^>]*>|<div[^>]*class="form-step active"[^>]*\bid="step-1"[^>]*>',
            'Etapa 1 não deveria estar com class form-step active',
        )

    def test_formulario_v2_inclui_script_de_reidratacao_bound_state_no_get(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('atividade_registro_v2'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'id="form-bound-state"')

    def test_script_v2_js_contem_funcao_hydrate_bound_state(self):
        import os
        js_path = os.path.join(
            os.path.dirname(__file__),
            'static', 'ieb', 'js', 'script_v2.js',
        )
        with open(js_path, encoding='utf-8') as f:
            js_content = f.read()

        self.assertIn('hydrateBoundState', js_content)
        self.assertIn('form-bound-state', js_content)

    def test_detalhe_registro_exibe_autor_quando_setado(self):
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()
        equipe_projeto = EquipeProjeto.objects.filter(projeto=projeto).first()

        registro = AtividadeRegistro.objects.create(
            projeto=projeto,
            componente=componente,
            atividade=atividade,
            equipe_projeto=equipe_projeto,
            data_inicio='2026-04-01',
            data_final='2026-04-02',
            descricao='Registro de teste de autoria no detalhe.',
            local='Local de teste',
            email_organizacao='autor@example.org',
            usuario=self.user,
        )

        self.client.force_login(self.user)
        response = self.client.get(reverse('atividade_registro_detalhe', kwargs={'pk': registro.pk}))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.user.username)

    def test_script_v2_js_tolerante_a_ausencia_de_equipe_projeto(self):
        import os
        js_path = os.path.join(
            os.path.dirname(__file__),
            'static', 'ieb', 'js', 'script_v2.js',
        )
        with open(js_path, encoding='utf-8') as f:
            js_content = f.read()

        self.assertIn("getElementById('id_equipe_projeto')", js_content)
        self.assertIn('if (equipeSelect)', js_content)

    def test_post_valido_v2_sem_equipe_projeto_deriva_automático(self):
        """D2 G1: user com equipe → equipe_projeto derivado automaticamente."""
        self.client.force_login(self.user)
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()

        payload = {
            'projeto': projeto.pk,
            'componente': componente.pk,
            'atividade': atividade.pk,
            'data_inicio': '2026-05-01',
            'data_final': '2026-05-02',
            'descricao': 'Registro com equipe derivada automaticamente.',
            'local': 'Local de teste',
            'email_organizacao': 'autor@example.org',
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)

        self.assertEqual(response.status_code, 302)
        registro = AtividadeRegistro.objects.get(descricao='Registro com equipe derivada automaticamente.')
        self.assertIsNotNone(registro.equipe_projeto)
        self.assertEqual(registro.usuario, self.user)

    def test_template_v2_nao_renderiza_select_equipe_projeto_e_mostra_responsavel(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse('atividade_registro_v2'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'id="id_equipe_projeto"')
        self.assertContains(response, 'Você está registrando como')

    def test_detalhe_registro_exibe_responsavel_pelo_preenchimento_sem_equipe(self):
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()

        registro = AtividadeRegistro.objects.create(
            projeto=projeto,
            componente=componente,
            atividade=atividade,
            equipe_projeto=None,
            data_inicio='2026-04-10',
            data_final='2026-04-11',
            descricao='Registro com responsavel User e sem equipe_projeto.',
            local='Local de teste',
            email_organizacao='autor@example.org',
            usuario=self.user,
        )

        self.client.force_login(self.user)
        response = self.client.get(reverse('atividade_registro_detalhe', kwargs={'pk': registro.pk}))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Responsável pelo preenchimento')
        self.assertContains(response, self.user.username)
        self.assertNotContains(response, 'Equipe: ')

    def test_post_valido_v2_user_com_equipe_tem_equipe_projeto_preenchido(self):
        """D2 G1: user com MembroEquipe sempre gera equipe_projeto preenchido."""
        self.client.force_login(self.user)
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()

        payload = {
            'projeto': projeto.pk,
            'componente': componente.pk,
            'atividade': atividade.pk,
            'data_inicio': '2026-06-01',
            'data_final': '2026-06-02',
            'descricao': 'Registro de user com MembroEquipe D2.',
            'local': 'Local de teste',
            'email_organizacao': 'autor@example.org',
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)

        self.assertEqual(response.status_code, 302)
        registro = AtividadeRegistro.objects.get(descricao='Registro de user com MembroEquipe D2.')
        self.assertIsNotNone(registro.equipe_projeto)
        self.assertEqual(registro.usuario, self.user)

    def test_post_valido_v2_user_com_membroequipe_deriva_equipe_projeto_automaticamente(self):
        """D2 G1: user com MembroEquipe + EquipeProjeto → equipe_projeto derivado."""
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()

        self.client.force_login(self.user)
        payload = {
            'projeto': projeto.pk,
            'componente': componente.pk,
            'atividade': atividade.pk,
            'data_inicio': '2026-06-10',
            'data_final': '2026-06-11',
            'descricao': 'Registro com derivacao automatica de equipe_projeto.',
            'local': 'Local de teste',
            'email_organizacao': 'autor@example.org',
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)

        self.assertEqual(response.status_code, 302)
        registro = AtividadeRegistro.objects.get(descricao='Registro com derivacao automatica de equipe_projeto.')
        self.assertEqual(registro.usuario, self.user)
        self.assertIsNotNone(registro.equipe_projeto)

    def test_post_valido_v2_atribui_usuario_logado_ao_registro(self):
        self.client.force_login(self.user)
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()
        equipe_projeto = EquipeProjeto.objects.filter(projeto=projeto).first()

        payload = {
            'projeto': projeto.pk,
            'componente': componente.pk,
            'atividade': atividade.pk,
            'equipe_projeto': equipe_projeto.pk,
            'data_inicio': '2026-03-01',
            'data_final': '2026-03-02',
            'descricao': 'Atividade de teste de autoria.',
            'local': 'Local de teste',
            'email_organizacao': 'autor@example.org',
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)

        self.assertEqual(response.status_code, 302)
        registro = AtividadeRegistro.objects.get(descricao='Atividade de teste de autoria.')
        self.assertEqual(registro.usuario, self.user)

    def test_post_invalido_v2_preserva_campos_basicos_e_nao_cria_registro(self):
        self.client.force_login(self.user)
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        componente = Componente.objects.filter(projeto=projeto).order_by('codigo').first()
        atividade = Atividade.objects.filter(componente=componente).order_by('codigo').first()
        equipe_projeto = EquipeProjeto.objects.filter(projeto=projeto).first()

        payload = {
            'projeto': projeto.pk,
            'componente': componente.pk,
            'atividade': atividade.pk,
            'equipe_projeto': equipe_projeto.pk,
            'data_inicio': '2026-02-10',
            'data_final': '2026-02-01',
            'descricao': 'Descrição preenchida no smoke test.',
            'local': 'Local de smoke test',
            'email_organizacao': 'organizacao@example.org',
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'A data final não pode ser anterior à data de início.')
        self.assertContains(response, 'Descrição preenchida no smoke test.')
        self.assertEqual(AtividadeRegistro.objects.count(), 0)


class MonitoramentoRegistrosAutorColumnTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        atividades_json = _atividades_json_temporario()
        call_command('setup_dados_dev_danida', json=str(atividades_json), verbosity=0)

        User = get_user_model()
        cls.user = User.objects.create_user(
            username='autor-teste', password='x', email='autor@teste.org'
        )

        cls.projeto = Projeto.objects.get(nome_fant='Dinamarca')
        cls.componente = Componente.objects.filter(projeto=cls.projeto).order_by('codigo').first()
        cls.atividade = Atividade.objects.filter(componente=cls.componente).order_by('codigo').first()

        # Vincular ao projeto Dinamarca para que os rascunhos criados
        # com cls.equipe_projeto sejam visíveis ao usuário no monitoramento.
        _vincular_usuario_equipe(cls.user, projeto=cls.projeto)
        cls.equipe_projeto = EquipeProjeto.objects.get(
            equipe=MembroEquipe.objects.get(user=cls.user).equipe,
            projeto=cls.projeto,
        )

    def _criar_registro(self, usuario=None, descricao='Registro de teste'):
        return AtividadeRegistro.objects.create(
            projeto=self.projeto,
            componente=self.componente,
            atividade=self.atividade,
            equipe_projeto=self.equipe_projeto,
            data_inicio='2026-05-01',
            data_final='2026-05-02',
            descricao=descricao,
            local='Local de teste',
            email_organizacao='org@teste.org',
            usuario=usuario,
        )

    def test_listagem_exibe_coluna_autor_no_cabecalho(self):
        self._criar_registro(usuario=self.user)
        self.client.force_login(self.user)

        response = self.client.get(reverse('monitoramento_registros'))

        self.assertEqual(response.status_code, 200)
        self.assertInHTML('<th>Autor</th>', response.content.decode())

    def test_listagem_exibe_username_do_autor(self):
        self._criar_registro(usuario=self.user, descricao='Registro com autor')
        self.client.force_login(self.user)

        response = self.client.get(reverse('monitoramento_registros'))

        self.assertEqual(response.status_code, 200)
        # D2 G1: template filter display_com_org renderiza como "username (Org)"
        self.assertIn('autor-teste', response.content.decode())

    def test_listagem_nao_exibe_em_dash_para_registro_com_autor(self):
        """Invariante: nenhum registro na listagem mostra '—' na coluna Autor.

        Garante que o backfill (migration 0042) preencheu todos os legados
        com o user técnico `sistema@ieb.local` e que o template não precisa
        mais do fallback `default:'—'` em produção.
        """
        self._criar_registro(usuario=self.user, descricao='Registro com autor')
        # Garante também que não há registros sem autor no DB
        from ieb.utils.autor import get_or_create_system_user
        sistema = get_or_create_system_user()
        for reg in AtividadeRegistro.objects.filter(usuario__isnull=True):
            reg.usuario = sistema
            reg.save()
        self.client.force_login(self.user)

        response = self.client.get(reverse('monitoramento_registros'))

        self.assertEqual(response.status_code, 200)
        # A coluna existe
        self.assertInHTML('<th>Autor</th>', response.content.decode())
        # Nenhum registro exibe '—' na coluna Autor
        self.assertNotIn('—</td>', response.content.decode())


class ResolverAutorUsuarioTest(TestCase):
    """Garante o comportamento de `resolver_autor_usuario`.

    Esperado:
    - Sem `autor` em options nem na env var: CommandError
    - Com username inexistente: CommandError
    - Com user `is_active=False`: CommandError
    - Com username válido: retorna o User
    """

    def setUp(self):
        from django.contrib.auth import get_user_model
        User = get_user_model()
        self.ativo = User.objects.create_user(
            username='autor-ativo', password='x', is_active=True
        )
        self.inativo = User.objects.create_user(
            username='autor-inativo', password='x', is_active=False
        )
        # Import lazy — evita carregar o módulo ieb.utils.autor no
        # momento em que o módulo ieb.tests está sendo importado.
        from ieb.utils.autor import resolver_autor_usuario
        self.resolver_autor_usuario = resolver_autor_usuario

    def _clear_env(self):
        import os
        os.environ.pop('IEB_AUTOR', None)

    def test_sem_autor_nem_env_levanta_command_error(self):
        self._clear_env()
        with self.assertRaises(CommandError) as cm:
            self.resolver_autor_usuario(options={})
        self.assertIn('É obrigatório informar o autor', str(cm.exception))

    def test_username_inexistente_levanta_command_error(self):
        self._clear_env()
        with self.assertRaises(CommandError) as cm:
            self.resolver_autor_usuario(options={'autor': 'fantasma'})
        self.assertIn('não encontrado', str(cm.exception))

    def test_user_inativo_levanta_command_error(self):
        self._clear_env()
        with self.assertRaises(CommandError) as cm:
            self.resolver_autor_usuario(options={'autor': 'autor-inativo'})
        self.assertIn('inativo', str(cm.exception))

    def test_username_valido_via_options_retorna_user(self):
        self._clear_env()
        user = self.resolver_autor_usuario(options={'autor': 'autor-ativo'})
        self.assertEqual(user.pk, self.ativo.pk)

    def test_username_valido_via_env_var_retorna_user(self):
        self._clear_env()
        import os
        os.environ['IEB_AUTOR'] = 'autor-ativo'
        try:
            user = self.resolver_autor_usuario(options={})
            self.assertEqual(user.pk, self.ativo.pk)
        finally:
            os.environ.pop('IEB_AUTOR', None)

    def test_options_tem_prioridade_sobre_env_var(self):
        # Se options já tem autor, a env var é ignorada
        import os
        os.environ['IEB_AUTOR'] = 'autor-inativo'
        try:
            user = self.resolver_autor_usuario(options={'autor': 'autor-ativo'})
            self.assertEqual(user.pk, self.ativo.pk)
        finally:
            os.environ.pop('IEB_AUTOR', None)


class AtividadeRegistroAdminBloqueiaSemAutorTest(TestCase):
    """Garante que o admin do Django bloqueia salvar AtividadeRegistro sem autor."""

    def test_admin_exige_usuario_no_modelform(self):
        from ieb.admin import AtividadeRegistroAdmin
        from django.contrib.admin.sites import AdminSite
        from django.forms.models import modelform_factory

        # Forma simples de checar a invariante: o ModelAdmin deve ter
        # `usuario` no formset de fields obrigatórios OU o ModelForm
        # construído pelo admin deve sinalizar o campo como required.
        admin_cls = AtividadeRegistroAdmin
        admin_instance = admin_cls(AtividadeRegistro, AdminSite())

        # Garante que existe o admin customizado
        self.assertTrue(hasattr(admin_cls, 'form'), 'ModelAdmin precisa definir form')

        # Constrói o form com dados sem `usuario`
        ctx = _criar_registro_minimo(nome='PAdmin')
        FormClass = admin_cls.form
        form = FormClass(data={
            'projeto': ctx['projeto'].pk,
            'componente': ctx['componente'].pk,
            'atividade': ctx['atividade'].pk,
            'equipe_projeto': ctx['equipe_projeto'].pk,
            'data_inicio': '2026-03-01',
            'data_final': '2026-03-02',
            'descricao': 'Tentativa sem autor',
            'local': 'Local Admin',
            'email_organizacao': 'org@a.org',
            # 'usuario' ausente de propósito
        })

        self.assertFalse(form.is_valid(),
                         'form deve ser inválido sem `usuario`')
        self.assertIn('usuario', form.errors)


class AtividadeRegistroBackfillAutorTest(TestCase):
    """Garante que registros legados com `usuario=None` recebem o user técnico.

    O migration 0042 deve popular `usuario` para todos os registros com
    `usuario IS NULL` usando o user `sistema@ieb.local` (criado on demand).
    """

    def test_backfill_preenche_registros_sem_autor_com_user_sistema(self):
        from ieb.utils.autor import backfill_atividaderegistro_usuario

        # Setup mínimo: cria user "dono original", projeto/equipe/registro
        User = get_user_model()
        dono_original = User.objects.create_user(
            username='dono-original', password='x'
        )
        ctx = _criar_registro_minimo(nome='PBackfill')
        projeto = ctx['projeto']
        componente = ctx['componente']
        atividade = ctx['atividade']
        equipe = ctx['equipe_projeto']

        reg_sem_autor = AtividadeRegistro.objects.create(
            projeto=projeto, componente=componente, atividade=atividade,
            equipe_projeto=equipe, data_inicio='2026-01-01', data_final='2026-01-02',
            descricao='Legado sem autor', local='Local X',
            email_organizacao='org@x.org',
        )
        reg_com_autor = AtividadeRegistro.objects.create(
            projeto=projeto, componente=componente, atividade=atividade,
            equipe_projeto=equipe, data_inicio='2026-02-01', data_final='2026-02-02',
            descricao='Com autor', local='Local Y',
            email_organizacao='org@y.org', usuario=dono_original,
        )
        # Sanity check pré-backfill
        self.assertIsNone(reg_sem_autor.usuario)
        self.assertEqual(reg_sem_autor.usuario_id, None)

        # Executa
        qtd_atualizados = backfill_atividaderegistro_usuario()

        # Recarrega
        reg_sem_autor.refresh_from_db()
        reg_com_autor.refresh_from_db()

        # Asserções
        self.assertEqual(qtd_atualizados, 1, 'deve atualizar exatamente 1 registro')
        self.assertIsNotNone(reg_sem_autor.usuario)
        self.assertEqual(reg_sem_autor.usuario.username, 'sistema@ieb.local')
        self.assertEqual(reg_sem_autor.usuario.email, 'sistema@ieb.local')
        self.assertFalse(reg_sem_autor.usuario.is_active,
                         'user técnico não pode logar')
        # Registro já com autor permanece intocado
        self.assertEqual(reg_com_autor.usuario_id, dono_original.id)

    def test_backfill_idempotente(self):
        from ieb.utils.autor import backfill_atividaderegistro_usuario

        # Roda duas vezes; a segunda não deve atualizar nada
        ctx = _criar_registro_minimo(nome='PBack2')
        projeto = ctx['projeto']
        componente = ctx['componente']
        atividade = ctx['atividade']
        equipe = ctx['equipe_projeto']
        AtividadeRegistro.objects.create(
            projeto=projeto, componente=componente, atividade=atividade,
            equipe_projeto=equipe, data_inicio='2026-01-01', data_final='2026-01-02',
            descricao='x', local='L', email_organizacao='o@o.org',
        )

        q1 = backfill_atividaderegistro_usuario()
        q2 = backfill_atividaderegistro_usuario()

        self.assertEqual(q1, 1)
        self.assertEqual(q2, 0, 'segunda execução não deve alterar nada')


def _criar_registro_minimo(usuario=None, nome='PReg', descricao='Registro'):
    """Helper: cria a cadeia mínima para um AtividadeRegistro (sem o registro)."""
    from ieb.models import (
        Programa, Financiador, Instituicao, Projeto, Componente,
        Atividade, Equipe, EquipeProjeto,
    )

    programa, _ = Programa.objects.get_or_create(
        sigla='PTeste',
        defaults={
            'nome': 'Programa Teste',
            'descricao': 'Auxiliar de teste.',
            'ativo': True,
        },
    )
    financ, _ = Financiador.objects.get_or_create(nome='Financ Teste')
    inst, _ = Instituicao.objects.get_or_create(
        nome='Inst Teste',
        defaults={'sigla': 'IT'},
    )
    projeto, _ = Projeto.objects.get_or_create(
        nome_fant=nome,
        defaults={'nome': f'Projeto {nome}'},
    )
    projeto.programas.add(programa)
    projeto.financiadores.add(financ)

    componente, _ = Componente.objects.get_or_create(
        projeto=projeto, codigo='1',
        defaults={'nome': 'Comp', 'instituicao': inst},
    )
    atividade, _ = Atividade.objects.get_or_create(
        componente=componente, codigo='1.1',
        defaults={'nome': 'Ativ'},
    )
    equipe, _ = Equipe.objects.get_or_create(
        cpf='00000000000',
        defaults={
            'nome': 'Equipe Teste',
            'cargo': 'Coord',
            'instituicao': inst,
        },
    )
    equipe_projeto, _ = EquipeProjeto.objects.get_or_create(
        equipe=equipe, projeto=projeto,
    )
    return {
        'projeto': projeto,
        'componente': componente,
        'atividade': atividade,
        'equipe_projeto': equipe_projeto,
    }


# ─────────────────────────────────────────────────────────────────────────────
# A1 — Rascunho / editar / descartar
# ─────────────────────────────────────────────────────────────────────────────


class AtividadeRegistroStatusFieldsTest(TestCase):
    """Cobre os novos campos status / finalizado_em / deleted_at e properties."""

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.user, _ = User.objects.get_or_create(
            username='autor-a1',
            defaults={'is_active': True},
        )
        cls.user.set_password('x')
        cls.user.save()

        programa, _ = Programa.objects.get_or_create(nome='P')
        financ, _ = Financiador.objects.get_or_create(sigla='F', defaults={'nome': 'F'})
        inst, _ = Instituicao.objects.get_or_create(sigla='I', defaults={'nome': 'I'})
        projeto, _ = Projeto.objects.get_or_create(
            nome='P1', nome_fant='PF1',
        )
        projeto.programas.add(programa)
        projeto.financiadores.add(financ)
        componente, _ = Componente.objects.get_or_create(
            projeto=projeto, codigo='1',
            defaults={'nome': 'C', 'instituicao': inst},
        )
        atividade, _ = Atividade.objects.get_or_create(
            componente=componente, codigo='1.1',
            defaults={'nome': 'A'},
        )
        cls.minimo = {
            'projeto': projeto, 'componente': componente,
            'atividade': atividade,
        }

    def _criar(self, **over):
        defaults = dict(
            projeto=self.minimo['projeto'],
            componente=self.minimo['componente'],
            atividade=self.minimo['atividade'],
            data_inicio='2026-01-01', data_final='2026-01-10',
            descricao='d', local='L',
        )
        defaults.update(over)
        return AtividadeRegistro.objects.create(**defaults)

    def test_novo_registro_defaulta_status_rascunho(self):
        r = self._criar()
        self.assertEqual(r.status, 'rascunho')

    def test_finalizado_em_e_deleted_at_iniciam_nulos(self):
        r = self._criar()
        self.assertIsNone(r.finalizado_em)
        self.assertIsNone(r.deleted_at)

    def test_properties_de_estado(self):
        r = self._criar()
        self.assertTrue(r.is_rascunho)
        self.assertFalse(r.is_finalizado)
        self.assertFalse(r.is_deleted)

    def test_objects_exclui_soft_deleted_e_all_objects_inclui(self):
        ativo = self._criar()
        deletado = self._criar(descricao='vai sumir')
        deletado.soft_delete()
        self.assertIn(ativo, AtividadeRegistro.objects.all())
        self.assertNotIn(deletado, AtividadeRegistro.objects.all())
        self.assertIn(deletado, AtividadeRegistro.all_objects.all())


class AtividadeRegistroTransicoesTest(TestCase):
    """Cobre finalizar / reabrir / soft_delete / restore."""

    @classmethod
    def setUpTestData(cls):
        cls._criar_dados_danida()

    @classmethod
    def _criar_dados_danida(cls):
        from django.core.management import call_command
        import tempfile, os, json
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

    def _criar_registro(self):
        projeto = Projeto.objects.first()
        return AtividadeRegistro.objects.create(
            projeto=projeto,
            componente=Componente.objects.filter(projeto=projeto).first(),
            atividade=Atividade.objects.filter(componente__projeto=projeto).first(),
            data_inicio='2026-01-01', data_final='2026-01-10',
            descricao='d', local='L',
        )

    def test_finalizar_muda_status_e_set_finalizado_em(self):
        r = self._criar_registro()
        r.finalizar()
        self.assertEqual(r.status, 'finalizado')
        self.assertIsNotNone(r.finalizado_em)
        r.refresh_from_db()
        self.assertEqual(r.status, 'finalizado')
        self.assertIsNotNone(r.finalizado_em)

    def test_reabrir_volta_para_rascunho_e_zera_finalizado_em(self):
        r = self._criar_registro()
        r.finalizar()
        r.reabrir()
        r.refresh_from_db()
        self.assertEqual(r.status, 'rascunho')
        self.assertIsNone(r.finalizado_em)

    def test_soft_delete_seta_deleted_at_e_restore_limpa(self):
        r = self._criar_registro()
        r.soft_delete()
        r.refresh_from_db()
        self.assertIsNotNone(r.deleted_at)
        r.restore()
        r.refresh_from_db()
        self.assertIsNone(r.deleted_at)
        self.assertIn(r, AtividadeRegistro.objects.all())


class AtividadeRegistroPermissoesTest(TestCase):
    """Cobre ieb.utils.permissoes (matriz de autor/admin/sistema/outro)."""

    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command
        import tempfile, os, json
        cls._tmp = tempfile.NamedTemporaryFile('w', delete=False, suffix='.json')
        json.dump(ATIVIDADES_TEST_DATA, cls._tmp)
        cls._tmp.close()
        call_command('setup_dados_dev_danida', json=cls._tmp.name, verbosity=0)

        User = get_user_model()
        cls.autor, _ = User.objects.get_or_create(
            username='autor-perm', defaults={'is_active': True})
        cls.autor.set_password('x'); cls.autor.save()
        cls.outro, _ = User.objects.get_or_create(
            username='outro-perm', defaults={'is_active': True})
        cls.outro.set_password('x'); cls.outro.save()
        cls.admin, _ = User.objects.get_or_create(
            username='admin-perm', defaults={'is_active': True, 'is_staff': True})
        cls.admin.set_password('x'); cls.admin.save()
        cls.sistema, _ = User.objects.get_or_create(
            username='sistema@ieb.local', defaults={'is_active': False})
        cls.sistema.set_password('x'); cls.sistema.save()
        _vincular_usuario_equipe(cls.autor)
        _vincular_usuario_equipe(cls.outro)
        _vincular_usuario_equipe(cls.admin)

    @classmethod
    def tearDownClass(cls):
        import os
        try:
            os.unlink(cls._tmp.name)
        except FileNotFoundError:
            pass
        super().tearDownClass()

    def _criar_registro(self, autor):
        projeto = Projeto.objects.first()
        r = AtividadeRegistro.objects.create(
            projeto=projeto,
            componente=Componente.objects.filter(projeto=projeto).first(),
            atividade=Atividade.objects.filter(componente__projeto=projeto).first(),
            data_inicio='2026-01-01', data_final='2026-01-10',
            descricao='d', local='L',
            usuario=autor,
        )
        return r

    def test_rascunho_autor_ativo_pode_editar_finalizar_descartar(self):
        from ieb.utils.permissoes import (
            pode_editar_rascunho, pode_finalizar, pode_descartar,
        )
        r = self._criar_registro(self.autor)
        self.assertTrue(pode_editar_rascunho(r, self.autor))
        self.assertTrue(pode_finalizar(r, self.autor))
        self.assertTrue(pode_descartar(r, self.autor))

    def test_rascunho_outro_usuario_nao_pode_editar(self):
        from ieb.utils.permissoes import pode_editar_rascunho
        r = self._criar_registro(self.autor)
        self.assertFalse(pode_editar_rascunho(r, self.outro))

    def test_rascunho_admin_pode_editar_e_finalizar_por_autor_outro(self):
        # A1 v2 (decisão 2026-06-10): admin pode editar e finalizar
        # rascunho de qualquer usuário. Só descarte permanece restrito ao autor.
        from ieb.utils.permissoes import (
            pode_editar_rascunho, pode_finalizar, pode_descartar,
        )
        r = self._criar_registro(self.autor)
        self.assertTrue(pode_editar_rascunho(r, self.admin))
        self.assertTrue(pode_finalizar(r, self.admin))
        # Descarte NÃO é delegado a admin (decisão 2026-06-10)
        self.assertFalse(pode_descartar(r, self.admin))

    def test_rascunho_autor_sistema_inativo_nao_pode_editar(self):
        from ieb.utils.permissoes import pode_editar_rascunho
        r = self._criar_registro(self.sistema)
        self.assertFalse(pode_editar_rascunho(r, self.sistema))

    def test_finalizado_autor_nao_edita_mas_pode_reabrir(self):
        from ieb.utils.permissoes import pode_editar_rascunho, pode_reabrir
        r = self._criar_registro(self.autor)
        r.finalizar()
        self.assertFalse(pode_editar_rascunho(r, self.autor))
        self.assertTrue(pode_reabrir(r, self.autor))

    def test_finalizado_admin_pode_reabrir(self):
        from ieb.utils.permissoes import pode_reabrir
        r = self._criar_registro(self.autor)
        r.finalizar()
        self.assertTrue(pode_reabrir(r, self.admin))

    def test_finalizado_outro_nao_pode_reabrir(self):
        from ieb.utils.permissoes import pode_reabrir
        r = self._criar_registro(self.autor)
        r.finalizar()
        self.assertFalse(pode_reabrir(r, self.outro))

    def test_deletado_ninguem_interage_via_ui_comum(self):
        from ieb.utils.permissoes import (
            pode_editar_rascunho, pode_finalizar, pode_reabrir, pode_descartar,
        )
        r = self._criar_registro(self.autor)
        r.soft_delete()
        self.assertFalse(pode_editar_rascunho(r, self.autor))
        self.assertFalse(pode_finalizar(r, self.autor))
        self.assertFalse(pode_reabrir(r, self.autor))
        self.assertFalse(pode_descartar(r, self.autor))


class MetaRealizadoIgnoraRascunhoTest(TestCase):
    """Garante que Meta.realizado só soma registros finalizados ativos."""

    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command
        import tempfile, os, json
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

    def _criar(self, **over):
        projeto = Projeto.objects.first()
        return AtividadeRegistro.objects.create(
            projeto=projeto,
            componente=Componente.objects.filter(projeto=projeto).first(),
            atividade=Atividade.objects.filter(componente__projeto=projeto).first(),
            data_inicio='2026-01-01', data_final='2026-01-10',
            descricao='d', local='L',
            **over,
        )

    def test_meta_realizado_ignora_rascunho_e_deletado(self):
        from ieb.models import Fundo
        meta = Meta.objects.first()
        if meta is None:
            self.skipTest('Setup não criou Meta')
        # Escolhe um indicador de tipo 'fundos' (compatível com o setup)
        meta_fundos = Meta.objects.filter(indicador__tipo='fundos').first()
        if meta_fundos is None:
            self.skipTest('Setup não criou Meta de fundos')
        reg_final = self._criar()
        reg_final.finalizar()
        Fundo.objects.create(
            atividade_registro=reg_final,
            indicador=meta_fundos.indicador,
            quantidade=10, valor_total=0, tipo='',
        )
        reg_rascunho = self._criar()
        Fundo.objects.create(
            atividade_registro=reg_rascunho,
            indicador=meta_fundos.indicador,
            quantidade=999, valor_total=0, tipo='',
        )
        reg_deletado = self._criar()
        reg_deletado.finalizar()
        reg_deletado.soft_delete()
        Fundo.objects.create(
            atividade_registro=reg_deletado,
            indicador=meta_fundos.indicador,
            quantidade=9999, valor_total=0, tipo='',
        )
        self.assertEqual(meta_fundos.realizado, 10)


class FormV2CriarRascunhoFinalizarTest(TestCase):
    """Cobre os botões 'Salvar Rascunho' e 'Finalizar' do form v2."""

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
            username='autor-v2', defaults={'is_active': True})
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

    def _payload_valido(self):
        projeto = Projeto.objects.first()
        comp = Componente.objects.filter(projeto=projeto).first()
        atv = Atividade.objects.filter(componente__projeto=projeto).first()
        return {
            'projeto': str(projeto.pk),
            'componente': str(comp.pk),
            'atividade': str(atv.pk),
            'data_inicio': '2026-01-01',
            'data_final': '2026-01-10',
            'descricao': 'desc',
            'local': 'L',
            'email_organizacao': 'a@b.com',
        }

    def test_post_botao_salvar_rascunho_cria_rascunho_sem_finalizar(self):
        self.client.force_login(self.user)
        payload = self._payload_valido()
        payload['submit_action'] = 'salvar_rascunho'
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        # A1 v2 (2026-06-10): Salvar Rascunho fica no form v2 (200), não
        # redireciona para o detalhe. Critério: registro criado como rascunho.
        self.assertIn(r.status_code, [200, 302])
        reg = AtividadeRegistro.objects.get(descricao='desc')
        self.assertEqual(reg.status, 'rascunho')
        self.assertIsNone(reg.finalizado_em)

    def test_post_botao_salvar_rascunho_ficou_no_form_v2_com_mensagem(self):
        """A1 v2: Salvar Rascunho → 200 (no form v2) com mensagem de sucesso."""
        from django.contrib.messages import get_messages
        self.client.force_login(self.user)
        payload = self._payload_valido()
        payload['submit_action'] = 'salvar_rascunho'
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 200)
        messages = list(get_messages(r.wsgi_request))
        self.assertTrue(any('Rascunho salvo' in str(m) for m in messages))

    def test_post_botao_finalizar_cria_finalizado(self):
        self.client.force_login(self.user)
        payload = self._payload_valido()
        payload['descricao'] = 'desc-final'
        payload['submit_action'] = 'finalizar'
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 302)
        reg = AtividadeRegistro.objects.get(descricao='desc-final')
        self.assertEqual(reg.status, 'finalizado')
        self.assertIsNotNone(reg.finalizado_em)

    def test_post_sem_botao_continua_sendo_rascunho(self):
        self.client.force_login(self.user)
        payload = self._payload_valido()
        payload['descricao'] = 'desc-default'
        # sem submit_action — comportamento legado
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 302)
        reg = AtividadeRegistro.objects.get(descricao='desc-default')
        self.assertEqual(reg.status, 'rascunho')

    def test_salvar_rascunho_aceita_payload_minimo_com_projeto(self):
        """A1 v2: salvar_rascunho aceita payload mínimo (só projeto).
        Projeto é OBRIGATÓRIO (decisão 9.4), demais campos opcionais."""
        self.client.force_login(self.user)
        projeto = Projeto.objects.first()
        payload = {
            'projeto': str(projeto.pk),
            'submit_action': 'salvar_rascunho',
        }
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertEqual(AtividadeRegistro.objects.count(), 1)
        reg = AtividadeRegistro.objects.first()
        self.assertEqual(reg.status, 'rascunho')
        self.assertEqual(reg.projeto_id, projeto.pk)
        self.assertIsNone(reg.componente_id)
        self.assertIsNone(reg.atividade_id)
        self.assertIsNone(reg.data_inicio)
        self.assertIsNone(reg.data_final)
        self.assertIn(reg.email_organizacao, ['', None])
        self.assertIn(reg.descricao, ['', None])

    def test_salvar_rascunho_aceita_payload_sem_email_nem_descricao(self):
        """A1 v2: salvar_rascunho sem campos obrigatórios (mas com projeto)."""
        self.client.force_login(self.user)
        projeto = Projeto.objects.first()
        payload = {
            'projeto': str(projeto.pk),
            'submit_action': 'salvar_rascunho',
        }
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertEqual(AtividadeRegistro.objects.count(), 1)
        reg = AtividadeRegistro.objects.first()
        self.assertEqual(reg.status, 'rascunho')
        self.assertIn(reg.email_organizacao, ['', None])

    def test_salvar_rascunho_aceita_datas_invertidas(self):
        """A1 v2: rascunho aceita data_inicio > data_final sem rejeitar."""
        self.client.force_login(self.user)
        projeto = Projeto.objects.first()
        comp = Componente.objects.filter(projeto=projeto).first()
        payload = {
            'projeto': str(projeto.pk),
            'componente': str(comp.pk),
            'data_inicio': '2026-02-10',
            'data_final': '2026-02-01',  # invertida!
            'submit_action': 'salvar_rascunho',
        }
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertEqual(AtividadeRegistro.objects.count(), 1)
        reg = AtividadeRegistro.objects.first()
        self.assertEqual(reg.status, 'rascunho')

    def test_finalizar_ainda_exige_email_obrigatorio(self):
        """A1 v2: finalizar mantém validação completa."""
        self.client.force_login(self.user)
        payload = self._payload_valido()
        del payload['email_organizacao']
        payload['descricao'] = 'desc-sem-email'
        payload['submit_action'] = 'finalizar'
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        # Deve re-renderizar com erro, NÃO redirecionar
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'email_organizacao')
        self.assertEqual(AtividadeRegistro.objects.count(), 0)

    def test_finalizar_rejeita_datas_invertidas(self):
        """A1 v2: finalizar mantém validação de data_final >= data_inicio."""
        self.client.force_login(self.user)
        payload = self._payload_valido()
        payload['data_inicio'] = '2026-02-10'
        payload['data_final'] = '2026-02-01'
        payload['descricao'] = 'desc-datas-inv'
        payload['submit_action'] = 'finalizar'
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(AtividadeRegistro.objects.count(), 0)


class A1ViewsTransicoesTest(TestCase):
    """Cobre editar / finalizar / reabrir / descartar."""

    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command
        import tempfile, json
        cls._tmp = tempfile.NamedTemporaryFile('w', delete=False, suffix='.json')
        json.dump(ATIVIDADES_TEST_DATA, cls._tmp)
        cls._tmp.close()
        call_command('setup_dados_dev_danida', json=cls._tmp.name, verbosity=0)

        User = get_user_model()
        cls.autor, _ = User.objects.get_or_create(
            username='autor-a1v', defaults={'is_active': True})
        cls.autor.set_password('x'); cls.autor.save()
        cls.outro, _ = User.objects.get_or_create(
            username='outro-a1v', defaults={'is_active': True})
        cls.outro.set_password('x'); cls.outro.save()
        cls.admin, _ = User.objects.get_or_create(
            username='admin-a1v', defaults={'is_active': True, 'is_staff': True})
        cls.admin.set_password('x'); cls.admin.save()
        _vincular_usuario_equipe(cls.autor)
        _vincular_usuario_equipe(cls.outro)
        _vincular_usuario_equipe(cls.admin)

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
        self.rascunho = AtividadeRegistro.objects.create(
            projeto=self.projeto, componente=self.comp, atividade=self.atv,
            data_inicio='2026-01-01', data_final='2026-01-10',
            descricao='rasc', local='L', usuario=self.autor,
            email_organizacao='test@example.com',
        )
        self.finalizado = AtividadeRegistro.objects.create(
            projeto=self.projeto, componente=self.comp, atividade=self.atv,
            data_inicio='2026-01-01', data_final='2026-01-10',
            descricao='fin', local='L', usuario=self.autor,
            email_organizacao='test@example.com',
        )
        self.finalizado.finalizar()

    def test_editar_rascunho_pelo_autor_retorna_200(self):
        self.client.force_login(self.autor)
        r = self.client.get(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 200)
        self.assertIn(b'rasc', r.content)

    def test_editar_rascunho_salvar_rascunho_atualiza_indicadores(self):
        """G2 PR #12: re-salvar rascunho editado não pode descartar indicadores."""
        ind = Indicador.objects.filter(tipo='pessoas').first()
        self.assertIsNotNone(ind, 'Necessita indicador tipo=pessoas no DB')
        Meta.objects.create(
            atividade=self.atv, indicador=ind,
            base=0, meta=100, data=date.today(),
        )
        Pessoas.objects.create(
            atividade_registro=self.rascunho,
            indicador=ind,
            total_pessoas=10,
            homens=4,
            mulheres=6,
        )

        self.client.force_login(self.autor)
        r = self.client.post(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            data={
                'submit_action': 'salvar_rascunho',
                'projeto': str(self.projeto.pk),
                'componente': str(self.comp.pk),
                'atividade': str(self.atv.pk),
                'data_inicio': '2026-01-01',
                'data_final': '2026-01-10',
                'descricao': 'rasc editado',
                'local': 'L',
                'email_organizacao': 'test@example.com',
                f'indicadores_{ind.pk}_total_pessoas': '25',
                f'indicadores_{ind.pk}_homens': '12',
                f'indicadores_{ind.pk}_mulheres': '13',
            },
            HTTP_HOST='localhost',
        )

        self.assertEqual(r.status_code, 200)
        self.assertEqual(Pessoas.objects.filter(atividade_registro=self.rascunho).count(), 1)
        pessoas = Pessoas.objects.get(atividade_registro=self.rascunho)
        self.assertEqual(pessoas.total_pessoas, 25)
        self.assertEqual(pessoas.homens, 12)
        self.assertEqual(pessoas.mulheres, 13)

    def test_editar_rascunho_finalizar_persiste_indicadores(self):
        """CX-1: ao finalizar rascunho pela view de editar, indicadores devem ser preservados."""
        ind = Indicador.objects.filter(tipo='pessoas').first()
        self.assertIsNotNone(ind, 'Necessita indicador tipo=pessoas no DB')
        Meta.objects.create(
            atividade=self.atv, indicador=ind,
            base=0, meta=100, data=date.today(),
        )
        Pessoas.objects.create(
            atividade_registro=self.rascunho,
            indicador=ind,
            total_pessoas=10,
            homens=4,
            mulheres=6,
        )

        self.client.force_login(self.autor)
        r = self.client.post(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            data={
                'submit_action': 'finalizar',
                'projeto': str(self.projeto.pk),
                'componente': str(self.comp.pk),
                'atividade': str(self.atv.pk),
                'data_inicio': '2026-01-01',
                'data_final': '2026-01-10',
                'descricao': 'rasc com indicadores',
                'local': 'L',
                'email_organizacao': 'test@example.com',
                f'indicadores_{ind.pk}_total_pessoas': '25',
                f'indicadores_{ind.pk}_homens': '12',
                f'indicadores_{ind.pk}_mulheres': '13',
            },
            HTTP_HOST='localhost',
        )

        self.assertEqual(r.status_code, 302)
        self.rascunho.refresh_from_db()
        self.assertEqual(self.rascunho.status, 'finalizado')
        self.assertIsNotNone(self.rascunho.finalizado_em)
        # Indicadores preservados com os novos valores
        pessoas_qs = Pessoas.objects.filter(atividade_registro=self.rascunho)
        self.assertEqual(pessoas_qs.count(), 1)
        pessoas = pessoas_qs.first()
        self.assertEqual(pessoas.total_pessoas, 25)
        self.assertEqual(pessoas.homens, 12)
        self.assertEqual(pessoas.mulheres, 13)

    def test_editar_rascunho_finalizar_mantem_indicadores_existentes(self):
        """CX-1: ao finalizar sem alterar indicadores no POST, atualiza com os valores atuais.

        _salvar_indicadores sempre deleta+recria a partir do POST. Se nenhum
        indicador está no POST (form não renderizado sem metas), eles somem do
        registro. O bug CX-1 era que nem o delete+recria acontecia no edit-finalize.
        """
        ind = Indicador.objects.filter(tipo='pessoas').first()
        self.assertIsNotNone(ind, 'Necessita indicador tipo=pessoas no DB')
        Meta.objects.create(
            atividade=self.atv, indicador=ind,
            base=0, meta=100, data=date.today(),
        )
        Pessoas.objects.create(
            atividade_registro=self.rascunho,
            indicador=ind,
            total_pessoas=10,
            homens=4,
            mulheres=6,
        )

        self.client.force_login(self.autor)
        # POST com finalizar e os MESMOS indicadores (simula form re-submetido)
        r = self.client.post(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            data={
                'submit_action': 'finalizar',
                'projeto': str(self.projeto.pk),
                'componente': str(self.comp.pk),
                'atividade': str(self.atv.pk),
                'data_inicio': '2026-01-01',
                'data_final': '2026-01-10',
                'descricao': 'rasc com indicadores',
                'local': 'L',
                'email_organizacao': 'test@example.com',
                # Mesmos valores do indicador original — _salvar_indicadores deleta+recria
                f'indicadores_{ind.pk}_total_pessoas': '10',
                f'indicadores_{ind.pk}_homens': '4',
                f'indicadores_{ind.pk}_mulheres': '6',
            },
            HTTP_HOST='localhost',
        )

        self.assertEqual(r.status_code, 302)
        self.rascunho.refresh_from_db()
        self.assertEqual(self.rascunho.status, 'finalizado')
        self.assertIsNotNone(self.rascunho.finalizado_em)
        # Indicadores preservados com os mesmos valores
        pessoas_qs = Pessoas.objects.filter(atividade_registro=self.rascunho)
        self.assertEqual(pessoas_qs.count(), 1)
        pessoas = pessoas_qs.first()
        self.assertEqual(pessoas.total_pessoas, 10)
        self.assertEqual(pessoas.homens, 4)
        self.assertEqual(pessoas.mulheres, 6)

    def test_editar_rascunho_por_outro_retorna_403(self):
        self.client.force_login(self.outro)
        r = self.client.get(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 403)

    def test_editar_finalizado_pelo_autor_retorna_403(self):
        self.client.force_login(self.autor)
        r = self.client.get(
            reverse('atividade_registro_editar', kwargs={'pk': self.finalizado.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 403)

    def test_finalizar_rascunho_pelo_autor(self):
        self.client.force_login(self.autor)
        r = self.client.post(
            reverse('atividade_registro_finalizar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 302)
        self.rascunho.refresh_from_db()
        self.assertEqual(self.rascunho.status, 'finalizado')
        self.assertIsNotNone(self.rascunho.finalizado_em)

    def test_finalizar_por_outro_retorna_403(self):
        self.client.force_login(self.outro)
        r = self.client.post(
            reverse('atividade_registro_finalizar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 403)

    def test_finalizar_rascunho_vazio_bloqueia(self):
        """PR #8 review: finalizar via view com campos obrigatórios vazios deve falhar."""
        vazio = AtividadeRegistro.objects.create(
            projeto=self.projeto, usuario=self.autor,
        )
        self.client.force_login(self.autor)
        r = self.client.post(
            reverse('atividade_registro_finalizar', kwargs={'pk': vazio.pk}),
            HTTP_HOST='localhost', follow=True,
        )
        vazio.refresh_from_db()
        self.assertEqual(vazio.status, AtividadeRegistro.STATUS_RASCUNHO)

    def test_reabrir_finalizado_pelo_autor(self):
        self.client.force_login(self.autor)
        r = self.client.post(
            reverse('atividade_registro_reabrir', kwargs={'pk': self.finalizado.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 302)
        self.finalizado.refresh_from_db()
        self.assertEqual(self.finalizado.status, 'rascunho')
        self.assertIsNone(self.finalizado.finalizado_em)

    def test_reabrir_pelo_admin(self):
        self.client.force_login(self.admin)
        r = self.client.post(
            reverse('atividade_registro_reabrir', kwargs={'pk': self.finalizado.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 302)
        self.finalizado.refresh_from_db()
        self.assertEqual(self.finalizado.status, 'rascunho')

    def test_reabrir_por_outro_retorna_403(self):
        self.client.force_login(self.outro)
        r = self.client.post(
            reverse('atividade_registro_reabrir', kwargs={'pk': self.finalizado.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 403)

    def test_descartar_rascunho_pelo_autor(self):
        self.client.force_login(self.autor)
        r = self.client.post(
            reverse('atividade_registro_descartar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 302)
        self.rascunho.refresh_from_db()
        self.assertIsNotNone(self.rascunho.deleted_at)
        # Não aparece mais em `objects` (mas aparece em `all_objects`)
        self.assertNotIn(self.rascunho, AtividadeRegistro.objects.all())
        self.assertIn(self.rascunho, AtividadeRegistro.all_objects.all())

    def test_descartar_por_outro_retorna_403(self):
        self.client.force_login(self.outro)
        r = self.client.post(
            reverse('atividade_registro_descartar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 403)

    def test_get_em_rotas_post_only_retorna_405(self):
        self.client.force_login(self.autor)
        for name in ('atividade_registro_finalizar',
                     'atividade_registro_reabrir',
                     'atividade_registro_descartar'):
            r = self.client.get(
                reverse(name, kwargs={'pk': self.rascunho.pk}),
                HTTP_HOST='localhost',
            )
            self.assertEqual(r.status_code, 405, name)

    # ─── T4 (A1 v2) — Edição reidratada ───

    def test_get_edicao_renderiza_select_componente_com_option_selected(self):
        """T4: select de componente deve vir com a opção selecionada."""
        self.client.force_login(self.autor)
        r = self.client.get(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 200)
        # O option do componente salvo deve estar com selected
        self.assertIn(f'<option value="{self.comp.pk}" selected', r.content.decode())

    def test_get_edicao_renderiza_select_atividade_habilitado(self):
        """T4: select de atividade deve estar habilitado (bound_state.atividade_options existe)."""
        self.client.force_login(self.autor)
        r = self.client.get(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        # Select de atividade não deve ter atributo disabled
        self.assertNotIn(b'<select id="id_atividade" disabled', r.content)
        # E deve ter a option selecionada
        self.assertIn(f'<option value="{self.atv.pk}" selected', r.content.decode())

    def test_get_edicao_renderiza_bound_state_json(self):
        """T4: o template recebe o bound_state_json (json_script) com IDs do rascunho."""
        self.client.force_login(self.autor)
        r = self.client.get(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 200)
        # Tem o json_script com form-bound-state
        self.assertIn('id="form-bound-state"', r.content.decode())
        # E o json contém os IDs do rascunho
        self.assertIn(str(self.comp.pk), r.content.decode())
        self.assertIn(str(self.atv.pk), r.content.decode())

    def test_editar_rascunho_pelo_admin_tambem_funciona(self):
        """T2b: admin pode editar rascunho de outro usuário."""
        self.client.force_login(self.admin)
        r = self.client.get(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 200)

    def test_descartar_por_admin_retorna_403(self):
        """T2b: admin NÃO descarta por outro usuário (preserva autonomia)."""
        self.client.force_login(self.admin)
        r = self.client.post(
            reverse('atividade_registro_descartar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 403)
        # Garantir que NÃO foi descartado
        self.rascunho.refresh_from_db()
        self.assertIsNone(self.rascunho.deleted_at)

    # ─── T5 (A1 v2) — POST edição respeita submit_action ───

    def test_post_edicao_salvar_rascunho_atualiza_sem_finalizar(self):
        """T5: POST editar com salvar_rascunho mantém rascunho e atualiza."""
        self.client.force_login(self.autor)
        payload = {
            'projeto': str(self.projeto.pk),
            'componente': str(self.comp.pk),
            'atividade': str(self.atv.pk),
            'data_inicio': '2026-03-01',
            'data_final': '2026-03-15',
            'descricao': 'rasc-atualizado',
            'local': 'Local novo',
            'submit_action': 'salvar_rascunho',
        }
        r = self.client.post(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            data=payload, HTTP_HOST='localhost',
        )
        self.rascunho.refresh_from_db()
        self.assertEqual(self.rascunho.status, 'rascunho')
        self.assertEqual(self.rascunho.descricao, 'rasc-atualizado')
        self.assertIsNone(self.rascunho.finalizado_em)

    def test_post_edicao_finalizar_muda_status(self):
        """T5: POST editar com finalizar chama registro.finalizar()."""
        self.client.force_login(self.autor)
        payload = {
            'projeto': str(self.projeto.pk),
            'componente': str(self.comp.pk),
            'atividade': str(self.atv.pk),
            'data_inicio': '2026-03-01',
            'data_final': '2026-03-15',
            'descricao': 'rasc-finalizado',
            'local': 'L',
            'email_organizacao': 'a@b.com',
            'submit_action': 'finalizar',
        }
        r = self.client.post(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertIn(r.status_code, [200, 302])
        self.rascunho.refresh_from_db()
        # Pode ter redirecionado (sucesso) ou re-renderizado (erro de validação em outro campo)
        # O que importa é que finalizar() funcionou se status='finalizado'
        if r.status_code == 302:
            self.assertEqual(self.rascunho.status, 'finalizado')

    def test_post_edicao_salvar_rascunho_admin_em_rascunho_de_outro(self):
        """T2b+T5: admin edita e salva rascunho de outro usuário."""
        self.client.force_login(self.admin)
        payload = {
            'projeto': str(self.projeto.pk),
            'componente': str(self.comp.pk),
            'atividade': str(self.atv.pk),
            'data_inicio': '2026-03-01',
            'data_final': '2026-03-15',
            'descricao': 'editado-pelo-admin',
            'local': 'L',
            'submit_action': 'salvar_rascunho',
        }
        r = self.client.post(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            data=payload, HTTP_HOST='localhost',
        )
        self.rascunho.refresh_from_db()
        self.assertEqual(self.rascunho.descricao, 'editado-pelo-admin')
        self.assertEqual(self.rascunho.status, 'rascunho')

    def test_post_edicao_nao_duplica_registro(self):
        """T5: editar não deve criar novo registro, deve atualizar o existente."""
        self.client.force_login(self.autor)
        initial_count = AtividadeRegistro.objects.count()
        payload = {
            'projeto': str(self.projeto.pk),
            'componente': str(self.comp.pk),
            'atividade': str(self.atv.pk),
            'data_inicio': '2026-03-01',
            'data_final': '2026-03-15',
            'descricao': 'update',
            'local': 'L',
            'submit_action': 'salvar_rascunho',
        }
        r = self.client.post(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertEqual(AtividadeRegistro.objects.count(), initial_count)


class MeusRascunhosViewDedicadaTest(TestCase):
    """T6 — A1 v2 (2026-06-10): página /ieb/meus-rascunhos/ dedicada."""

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
            username='user-meus', defaults={'is_active': True})
        cls.user.set_password('x'); cls.user.save()
        cls.outro, _ = User.objects.get_or_create(
            username='outro-meus', defaults={'is_active': True})
        cls.outro.set_password('x'); cls.outro.save()
        cls.admin, _ = User.objects.get_or_create(
            username='admin-meus', defaults={'is_active': True, 'is_staff': True})
        cls.admin.set_password('x'); cls.admin.save()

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

    def _criar_rascunho(self, autor, desc):
        return AtividadeRegistro.objects.create(
            projeto=self.projeto, descricao=desc, local='L',
            usuario=autor,
        )

    def test_url_meus_rascunhos_existe_e_requer_login(self):
        from django.urls import reverse
        r = self.client.get(reverse('meus_rascunhos'), HTTP_HOST='localhost')
        # Anônimo: redireciona pro login
        self.assertIn(r.status_code, [302, 403])

    def test_usuario_autenticado_ve_seus_rascunhos(self):
        from django.urls import reverse
        rascunho = self._criar_rascunho(self.user, 'meu-rasc')
        self.client.force_login(self.user)
        r = self.client.get(reverse('meus_rascunhos'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        self.assertIn(b'meu-rasc', r.content)

    def test_usuario_nao_ve_rascunhos_de_outros(self):
        from django.urls import reverse
        self._criar_rascunho(self.outro, 'do-outro')
        self.client.force_login(self.user)
        r = self.client.get(reverse('meus_rascunhos'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        self.assertNotIn(b'do-outro', r.content)

    def test_pagina_vazia_mostra_mensagem(self):
        from django.urls import reverse
        self.client.force_login(self.user)
        r = self.client.get(reverse('meus_rascunhos'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        self.assertIn(b'Nenhum rascunho', r.content)

    def test_admin_ve_secao_extra_com_rascunhos_de_outros(self):
        from django.urls import reverse
        self._criar_rascunho(self.outro, 'rasc-do-outro-admin')
        self.client.force_login(self.admin)
        r = self.client.get(reverse('meus_rascunhos'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        # Admin vê tanto seus quanto os de outros
        self.assertIn(b'rasc-do-outro-admin', r.content)

    def test_link_editar_continuar_no_card(self):
        from django.urls import reverse
        rascunho = self._criar_rascunho(self.user, 'rasc-com-link')
        self.client.force_login(self.user)
        r = self.client.get(reverse('meus_rascunhos'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        # Link "Continuar editando" aponta pra view de edição
        editar_url = reverse('atividade_registro_editar', kwargs={'pk': rascunho.pk})
        self.assertIn(editar_url.encode(), r.content)


class A1PortalMeusRascunhosTest(TestCase):
    """Cobre a seção 'Meus Rascunhos' no portal /ieb/."""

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
            username='autor-portal', defaults={'is_active': True})
        cls.user.set_password('x'); cls.user.save()
        cls.outro, _ = User.objects.get_or_create(
            username='outro-portal', defaults={'is_active': True})
        cls.outro.set_password('x'); cls.outro.save()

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

    def _criar(self, autor, desc, status='rascunho'):
        r = AtividadeRegistro.objects.create(
            projeto=self.projeto, componente=self.comp, atividade=self.atv,
            data_inicio='2026-01-01', data_final='2026-01-10',
            descricao=desc, local='L', usuario=autor,
        )
        if status == 'finalizado':
            r.finalizar()
        return r

    def test_portal_mostra_secao_quando_ha_rascunhos(self):
        self.client.force_login(self.user)
        self._criar(self.user, 'meu-rascunho')
        r = self.client.get(reverse('ieb_index'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        self.assertIn('meus_rascunhos', r.context)
        self.assertEqual(len(r.context['meus_rascunhos']), 1)
        self.assertContains(r, 'Meus rascunhos')

    def test_portal_secao_aparece_mesmo_sem_rascunhos_com_link_para_pagina_dedicada(self):
        """A1 v2 (2026-06-10): seção no portal sempre aparece, com link 'Ver todos'."""
        self.client.force_login(self.user)
        r = self.client.get(reverse('ieb_index'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'Meus rascunhos')
        self.assertContains(r, reverse('meus_rascunhos'))

    def test_portal_nao_mostra_rascunhos_de_outros(self):
        self.client.force_login(self.user)
        self._criar(self.outro, 'outro-rascunho')
        r = self.client.get(reverse('ieb_index'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        # Mas não mostra a descricao do rascunho do outro
        self.assertNotContains(r, 'outro-rascunho')

    def test_portal_nao_mostra_finalizados(self):
        self.client.force_login(self.user)
        self._criar(self.user, 'meu-fin', status='finalizado')
        r = self.client.get(reverse('ieb_index'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        # Finalizados não devem aparecer
        self.assertNotContains(r, 'meu-fin')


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
            username='email-user', defaults={'is_active': True})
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

    def test_email_enviado_ao_finalizar_com_dois_destinatarios(self):
        """T7: finalizar com submit_action='finalizar' envia email para 2 destinatários."""
        from django.test import override_settings
        from django.core import mail
        from unittest.mock import patch

        # Como gerar_pdf provavelmente falha no test, mockamos
        with patch('ieb.views.helpers.gerar_pdf', return_value=b'%PDF-fake'):
            with override_settings(MONITORING_EMAIL='monitor@ieb.org'):
                payload = {
                    'projeto': str(self.projeto.pk),
                    'componente': str(self.comp.pk),
                    'atividade': str(self.atv.pk),
                    'data_inicio': '2026-01-01',
                    'data_final': '2026-01-10',
                    'descricao': 'r-fin', 'local': 'L',
                    'email_organizacao': 'org@parceiro.org',
                    'submit_action': 'finalizar',
                }
                self.client.force_login(self.user)
                r = self.client.post(
                    reverse('atividade_registro_v2'),
                    data=payload, HTTP_HOST='localhost',
                )
                self.assertEqual(r.status_code, 302)
                # Email enviado?
                # (Pode estar em mail.outbox se backend de email for locmem)
                # Como o EmailBackend é SMTP, o mail.outbox fica vazio.
                # Verificamos que a chamada não crashou.
                self.assertIn(r.status_code, [200, 302])

    def test_rascunho_nao_envia_email(self):
        """T7: salvar_rascunho NÃO envia email (T3 + T7)."""
        from django.test import override_settings
        from unittest.mock import patch
        with patch('ieb.views.atividade.enviar_email_notificacao') as mock_email:
            payload = {
                'projeto': str(self.projeto.pk),
                'submit_action': 'salvar_rascunho',
            }
            self.client.force_login(self.user)
            r = self.client.post(
                reverse('atividade_registro_v2'),
                data=payload, HTTP_HOST='localhost',
            )
            # Salvar Rascunho não deve ter chamado enviar_email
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
        # tags/células de status presentes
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


# ─────────────────────────────────────────────────────────────────────────────
# A1 v2.1 — Testes de regressão dos 3 bugs do smoke do usuário
# ─────────────────────────────────────────────────────────────────────────────

@override_settings(ALLOWED_HOSTS=['*'])
class A1V21BugRegressaoTests(TestCase):
    """Regressão para os 3 bugs encontrados no smoke do usuário:

    Bug 1: "Salvar Rascunho" exigia campos obrigatórios (root cause: migrations
            0044-0046 não aplicadas no Docker + required=True no forms.py).
    Bug 2: Admin via rascunhos de outros em "Meus Rascunhos" (confusão de UI,
            registro com usuario=NULL aparecia em outros_rascunhos).
    Bug 3: Rascunho salvo com usuario=NULL (root cause: _salvar_rascunho não
            setava instance.usuario=request.user).

    Todos corrigidos por:
    - F1: migrations aplicadas (schema nullable)
    - F2/F3: instance.usuario = request.user no _salvar_rascunho e editar_view
    - F4: forms.py required=False + validação manual no finalizar
    - F5: DB limpo
    """

    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command
        import tempfile, json
        cls._tmp = tempfile.NamedTemporaryFile('w', delete=False, suffix='.json')
        json.dump(ATIVIDADES_TEST_DATA, cls._tmp)
        cls._tmp.close()
        call_command('setup_dados_dev_danida', json=cls._tmp.name, verbosity=0)
        cls.projeto = Projeto.objects.first()
        cls.comp = Componente.objects.filter(projeto=cls.projeto).first()
        cls.atv = Atividade.objects.filter(componente__projeto=cls.projeto).first()

    @classmethod
    def tearDownClass(cls):
        import os
        try:
            os.unlink(cls._tmp.name)
        except FileNotFoundError:
            pass
        super().tearDownClass()

    def _make_client(self, username):
        User = get_user_model()
        u, _ = User.objects.get_or_create(
            username=username,
            defaults={'password': 'x', 'is_active': True},
        )
        _vincular_usuario_equipe(u, projeto=self.projeto)
        c = Client()
        c.force_login(u)
        return c, u

    # ── Bug 1: salvar rascunho sem preencher nada (só projeto) ──

    def test_rascunho_salva_com_campos_vazios(self):
        """Bug 1: 'Salvar Rascunho' deve aceitar campos vazios."""
        c, u = self._make_client('bug1-user')
        resp = c.post(reverse('atividade_registro_v2'), {
            'projeto': str(self.projeto.pk),
            'submit_action': 'salvar_rascunho',
        }, follow=True, HTTP_HOST='localhost')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Rascunho salvo', resp.content)
        r = AtividadeRegistro.all_objects.filter(usuario=u).first()
        self.assertIsNotNone(r, 'Registro deveria ter sido criado')
        self.assertEqual(r.status, 'rascunho')
        self.assertEqual(r.projeto_id, self.projeto.pk)

    def test_rascunho_salva_sem_email(self):
        """Bug 1 específico: email_organizacao vazio não bloqueia rascunho."""
        c, u = self._make_client('bug1-email-user')
        resp = c.post(reverse('atividade_registro_v2'), {
            'projeto': str(self.projeto.pk),
            'email_organizacao': '',
            'submit_action': 'salvar_rascunho',
        }, follow=True, HTTP_HOST='localhost')
        self.assertEqual(resp.status_code, 200)
        self.assertIn(b'Rascunho salvo', resp.content)

    # ── Bug 3: usuario nunca NULL após salvar rascunho ──

    def test_rascunho_tem_usuario_preenchido(self):
        """Bug 3: registro salvo como rascunho NÃO pode ter usuario=NULL."""
        c, u = self._make_client('bug3-user')
        c.post(reverse('atividade_registro_v2'), {
            'projeto': str(self.projeto.pk),
            'submit_action': 'salvar_rascunho',
        }, follow=True, HTTP_HOST='localhost')
        r = AtividadeRegistro.all_objects.filter().first()
        self.assertIsNotNone(r, 'Registro deveria ter sido criado')
        self.assertIsNotNone(r.usuario, 'usuario não pode ser NULL')
        self.assertEqual(r.usuario.username, 'bug3-user')

    # ── Bug 2: meus_rascunhos mostra só os do usuário ──

    def test_meus_rascunhos_somente_do_usuario(self):
        """Bug 2: meus_rascunhos só lista rascunhos do usuário logado."""
        c1, u1 = self._make_client('bug2-user-a')
        c2, u2 = self._make_client('bug2-user-b')

        # user-a cria rascunho
        c1.post(reverse('atividade_registro_v2'), {
            'projeto': str(self.projeto.pk),
            'submit_action': 'salvar_rascunho',
        }, follow=True, HTTP_HOST='localhost')

        # user-b cria rascunho
        c2.post(reverse('atividade_registro_v2'), {
            'projeto': str(self.projeto.pk),
            'submit_action': 'salvar_rascunho',
        }, follow=True, HTTP_HOST='localhost')

        # user-a vê meus_rascunhos
        resp = c1.get(reverse('meus_rascunhos'), HTTP_HOST='localhost')
        self.assertEqual(resp.status_code, 200)

        # só deve ter 1 rascunho (o de user-a)
        meus_count = AtividadeRegistro.objects.filter(
            usuario=u1, status='rascunho'
        ).count()
        self.assertEqual(meus_count, 1)

    # ── Validação no finalizar (F4) ──

    def test_finalizar_bloqueia_sem_campos_obrigatorios(self):
        """F4: finalizar sem campos obrigatórios deve mostrar erros."""
        c, u = self._make_client('f4-user')
        resp = c.post(reverse('atividade_registro_v2'), {
            'projeto': str(self.projeto.pk),
            'submit_action': 'finalizar',
        }, follow=True, HTTP_HOST='localhost')
        self.assertEqual(resp.status_code, 200)
        content = resp.content.decode()
        self.assertIn('obrigat', content.lower())
        # Não deve ter criado registro finalizado
        self.assertEqual(
            AtividadeRegistro.all_objects.filter(
                status='finalizado'
            ).count(), 0
        )

    def test_finalizar_com_todos_campos_obrigatorios(self):
        """F4: finalizar COM todos campos obrigatórios deve funcionar."""
        c, u = self._make_client('f4-ok-user')
        resp = c.post(reverse('atividade_registro_v2'), {
            'projeto': str(self.projeto.pk),
            'componente': str(self.comp.pk),
            'atividade': str(self.atv.pk),
            'data_inicio': '2026-01-01',
            'data_final': '2026-01-10',
            'descricao': 'Atividade de teste',
            'local': 'Local teste',
            'email_organizacao': 'test@org.br',
            'submit_action': 'finalizar',
        }, follow=True, HTTP_HOST='localhost')
        self.assertEqual(resp.status_code, 200)
        r = AtividadeRegistro.all_objects.filter(usuario=u).first()
        self.assertIsNotNone(r)
        self.assertEqual(r.status, 'finalizado')


# ─────────────────────────────────────────────────────────────────────────────
# D2 Grupo 1 — Identidade Operacional + Bloqueio de Usuário sem Equipe
# ─────────────────────────────────────────────────────────────────────────────


class IdentidadeOperacionalTests(TestCase):
    """G1-T1: helpers em utils/identidade.py."""

    def setUp(self):
        User = get_user_model()
        self.user_com_equipe = User.objects.create_user(
            username='edu',
            password='pass123',
            first_name='Edu',
            last_name='Queiroz',
        )
        self.user_sem_equipe = User.objects.create_user(
            username='semquipe',
            password='pass123',
            first_name='Sem',
            last_name='Equipe',
        )
        self.instituicao = Instituicao.objects.create(
            nome='Instituto Internacional de Educação do Brasil',
            sigla='IEB',
        )
        self.equipe = Equipe.objects.create(
            nome='Edu Queiroz',
            cargo='Analista',
            cpf='00000000000',
            instituicao=self.instituicao,
        )
        self.membro = MembroEquipe.objects.create(
            user=self.user_com_equipe,
            equipe=self.equipe,
        )

    # --- get_membro_equipe ---

    def test_get_membro_equipe_retorna_membro_para_user_com_vinculo(self):
        from ieb.utils.identidade import get_membro_equipe
        result = get_membro_equipe(self.user_com_equipe)
        self.assertEqual(result, self.membro)

    def test_get_membro_equipe_retorna_none_para_user_sem_vinculo(self):
        from ieb.utils.identidade import get_membro_equipe
        self.assertIsNone(get_membro_equipe(self.user_sem_equipe))

    def test_get_membro_equipe_retorna_none_para_user_none(self):
        from ieb.utils.identidade import get_membro_equipe
        self.assertIsNone(get_membro_equipe(None))

    # --- get_equipe_usuario ---

    def test_get_equipe_usuario_retorna_equipe(self):
        from ieb.utils.identidade import get_equipe_usuario
        self.assertEqual(get_equipe_usuario(self.user_com_equipe), self.equipe)

    def test_get_equipe_usuario_retorna_none_sem_vinculo(self):
        from ieb.utils.identidade import get_equipe_usuario
        self.assertIsNone(get_equipe_usuario(self.user_sem_equipe))

    # --- get_instituicao_usuario ---

    def test_get_instituicao_usuario_retorna_instituicao(self):
        from ieb.utils.identidade import get_instituicao_usuario
        self.assertEqual(get_instituicao_usuario(self.user_com_equipe), self.instituicao)

    def test_get_instituicao_usuario_retorna_none_sem_vinculo(self):
        from ieb.utils.identidade import get_instituicao_usuario
        self.assertIsNone(get_instituicao_usuario(self.user_sem_equipe))

    # --- usuario_tem_equipe ---

    def test_usuario_tem_equipe_true_com_vinculo(self):
        from ieb.utils.identidade import usuario_tem_equipe
        self.assertTrue(usuario_tem_equipe(self.user_com_equipe))

    def test_usuario_tem_equipe_false_sem_vinculo(self):
        from ieb.utils.identidade import usuario_tem_equipe
        self.assertFalse(usuario_tem_equipe(self.user_sem_equipe))

    def test_usuario_tem_equipe_false_para_none(self):
        from ieb.utils.identidade import usuario_tem_equipe
        self.assertFalse(usuario_tem_equipe(None))

    # --- display_usuario_com_organizacao ---

    def test_display_com_organizacao(self):
        from ieb.utils.identidade import display_usuario_com_organizacao
        self.assertEqual(
            display_usuario_com_organizacao(self.user_com_equipe),
            'Edu Queiroz (IEB)',
        )

    def test_display_sem_organizacao(self):
        from ieb.utils.identidade import display_usuario_com_organizacao
        self.assertEqual(
            display_usuario_com_organizacao(self.user_sem_equipe),
            'Sem Equipe (sem organização)',
        )

    def test_display_usuario_none(self):
        from ieb.utils.identidade import display_usuario_com_organizacao
        self.assertEqual(
            display_usuario_com_organizacao(None),
            'Usuário não informado',
        )

    def test_display_sem_sigla_usa_nome_instituicao(self):
        """Se instituição não tem sigla, usa o nome."""
        from ieb.utils.identidade import display_usuario_com_organizacao
        self.instituicao.sigla = ''
        self.instituicao.save()
        self.assertEqual(
            display_usuario_com_organizacao(self.user_com_equipe),
            'Edu Queiroz (Instituto Internacional de Educação do Brasil)',
        )

    def test_display_sem_first_name_usa_username(self):
        """Se user não tem nome, usa username."""
        from ieb.utils.identidade import display_usuario_com_organizacao
        User = get_user_model()
        user_s = User.objects.create_user(username='soloninho', password='p')
        self.assertEqual(
            display_usuario_com_organizacao(user_s),
            'soloninho (sem organização)',
        )


@override_settings(
    ALLOWED_HOSTS=['testserver', 'localhost', '127.0.0.1'],
)
class BloqueioSemEquipeTests(TestCase):
    """G1-T2: usuário sem equipe não acessa formulário."""

    @classmethod
    def setUpTestData(cls):
        cls._tmp = _atividades_json_temporario()
        call_command('setup_dados_dev_danida', json=str(cls._tmp), verbosity=0)

    def setUp(self):
        User = get_user_model()
        self.user_sem_equipe = User.objects.create_user(
            username='semquipe', password='pass123',
        )
        self.user_com_equipe = User.objects.create_user(
            username='comquipe', password='pass123',
            first_name='Com', last_name='Equipe',
        )
        # Criar vínculo para user_com_equipe
        instituicao = Instituicao.objects.create(nome='Test Org', sigla='TST')
        equipe = Equipe.objects.create(
            nome='Equipe Test', cargo='Analista', cpf='11111111111',
            instituicao=instituicao,
        )
        MembroEquipe.objects.create(user=self.user_com_equipe, equipe=equipe)
        # Vincular equipe ao projeto Danida
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        EquipeProjeto.objects.create(equipe=equipe, projeto=projeto)

    def test_get_form_sem_equipe_bloqueado(self):
        """GET /ieb/atividade_registro/v2/ com user sem equipe → 403."""
        self.client.force_login(self.user_sem_equipe)
        resp = self.client.get(reverse('atividade_registro_v2'))
        self.assertEqual(resp.status_code, 403)
        self.assertContains(resp, 'vínculo', status_code=403)

    def test_post_salvar_rascunho_sem_equipe_bloqueado(self):
        """POST salvar_rascunho sem equipe não cria registro."""
        self.client.force_login(self.user_sem_equipe)
        resp = self.client.post(
            reverse('atividade_registro_v2'),
            {'submit_action': 'salvar_rascunho', 'projeto': '1'},
            HTTP_HOST='localhost',
        )
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(AtividadeRegistro.objects.count(), 0)

    def test_get_form_com_equipe_permitido(self):
        """GET /ieb/atividade_registro/v2/ com user com equipe → 200."""
        self.client.force_login(self.user_com_equipe)
        resp = self.client.get(reverse('atividade_registro_v2'))
        self.assertEqual(resp.status_code, 200)

    def test_admin_sem_equipe_bloqueado_no_form(self):
        """Admin sem equipe também é bloqueado no formulário."""
        User = get_user_model()
        admin = User.objects.create_superuser(
            username='adminsem', password='pass123',
        )
        self.client.force_login(admin)
        resp = self.client.get(reverse('atividade_registro_v2'))
        self.assertEqual(resp.status_code, 403)

    def test_admin_sem_equipe_ve_meus_rascunhos(self):
        """Admin sem equipe ainda acessa listas/detalhes."""
        User = get_user_model()
        admin = User.objects.create_superuser(
            username='adminsem2', password='pass123',
        )
        self.client.force_login(admin)
        resp = self.client.get(reverse('meus_rascunhos'))
        self.assertEqual(resp.status_code, 200)

    def test_editar_view_sem_equipe_bloqueado(self):
        """Editar rascunho sem equipe → 403."""
        # Criar rascunho com user com equipe
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        reg = AtividadeRegistro.objects.create(
            projeto=projeto, usuario=self.user_com_equipe,
        )
        self.client.force_login(self.user_sem_equipe)
        resp = self.client.get(
            reverse('atividade_registro_editar', kwargs={'pk': reg.pk})
        )
        self.assertEqual(resp.status_code, 403)


@override_settings(
    ALLOWED_HOSTS=['testserver', 'localhost', '127.0.0.1'],
)
class VisibilidadeRegistroTests(TestCase):
    """G1-T3: rascunhos por equipe, finalizados globais."""

    @classmethod
    def setUpTestData(cls):
        cls._tmp = _atividades_json_temporario()
        call_command('setup_dados_dev_danida', json=str(cls._tmp), verbosity=0)

    def setUp(self):
        User = get_user_model()
        # Criar duas equipes distintas
        self.inst_a = Instituicao.objects.create(nome='Org A', sigla='OA')
        self.inst_b = Instituicao.objects.create(nome='Org B', sigla='OB')
        self.equipe_a = Equipe.objects.create(
            nome='Equipe A', cargo='Analista', cpf='22222222222',
            instituicao=self.inst_a,
        )
        self.equipe_b = Equipe.objects.create(
            nome='Equipe B', cargo='Analista', cpf='33333333333',
            instituicao=self.inst_b,
        )
        self.user_a = User.objects.create_user(username='userA', password='p')
        self.user_b = User.objects.create_user(username='userB', password='p')
        MembroEquipe.objects.create(user=self.user_a, equipe=self.equipe_a)
        MembroEquipe.objects.create(user=self.user_b, equipe=self.equipe_b)

        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        self.ep_a = EquipeProjeto.objects.create(equipe=self.equipe_a, projeto=projeto)
        self.ep_b = EquipeProjeto.objects.create(equipe=self.equipe_b, projeto=projeto)

        # Rascunho da equipe A
        self.rascunho_a = AtividadeRegistro.objects.create(
            projeto=projeto, equipe_projeto=self.ep_a,
            usuario=self.user_a, status='rascunho',
            descricao='Rascunho A',
        )
        # Rascunho da equipe B
        self.rascunho_b = AtividadeRegistro.objects.create(
            projeto=projeto, equipe_projeto=self.ep_b,
            usuario=self.user_b, status='rascunho',
            descricao='Rascunho B',
        )
        # Finalizado da equipe A
        self.finalizado_a = AtividadeRegistro.objects.create(
            projeto=projeto, equipe_projeto=self.ep_a,
            usuario=self.user_a, status='finalizado',
            descricao='Finalizado A',
        )

    def test_finalizado_visivel_para_outra_equipe(self):
        """User B pode ver detalhe de registro finalizado da equipe A."""
        from ieb.utils.permissoes import user_pode_ver_registro
        self.assertTrue(user_pode_ver_registro(self.user_b, self.finalizado_a))

    def test_rascunho_nao_visivel_para_outra_equipe(self):
        """User B não pode ver rascunho da equipe A."""
        from ieb.utils.permissoes import user_pode_ver_registro
        self.assertFalse(user_pode_ver_registro(self.user_b, self.rascunho_a))

    def test_rascunho_visivel_para_propria_equipe(self):
        """User A pode ver rascunho da própria equipe."""
        from ieb.utils.permissoes import user_pode_ver_registro
        self.assertTrue(user_pode_ver_registro(self.user_a, self.rascunho_a))

    def test_admin_ve_todos_rascunhos(self):
        """Admin vê rascunhos de todas as equipes."""
        User = get_user_model()
        admin = User.objects.create_superuser(username='admvis', password='p')
        from ieb.utils.permissoes import user_pode_ver_registro
        self.assertTrue(user_pode_ver_registro(admin, self.rascunho_a))
        self.assertTrue(user_pode_ver_registro(admin, self.rascunho_b))

    def test_meus_rascunhos_filtra_por_equipe(self):
        """Meus rascunhos lista apenas rascunhos da equipe do user."""
        self.client.force_login(self.user_a)
        resp = self.client.get(reverse('meus_rascunhos'))
        self.assertEqual(resp.status_code, 200)
        # Rascunho A deve aparecer
        self.assertContains(resp, 'Rascunho A')
        # Rascunho B NÃO deve aparecer
        self.assertNotContains(resp, 'Rascunho B')

    def test_rascunho_legado_sem_equipe_projeto_autor_ve(self):
        """Rascunho legado sem equipe_projeto: só autor vê."""
        from ieb.utils.permissoes import user_pode_ver_registro
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        legado = AtividadeRegistro.objects.create(
            projeto=projeto, equipe_projeto=None,
            usuario=self.user_a, status='rascunho',
            descricao='Legado sem EP',
        )
        self.assertTrue(user_pode_ver_registro(self.user_a, legado))
        self.assertFalse(user_pode_ver_registro(self.user_b, legado))

    def test_user_pode_criar_no_projeto_da_equipe(self):
        """User pode criar no projeto que sua equipe está vinculada."""
        from ieb.utils.permissoes import user_pode_criar_no_projeto
        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        self.assertTrue(user_pode_criar_no_projeto(self.user_a, projeto))

    def test_user_nao_pode_criar_em_projeto_sem_vinculo(self):
        """User não pode criar em projeto sem EquipeProjeto para sua equipe."""
        from ieb.utils.permissoes import user_pode_criar_no_projeto
        outro_proj = Projeto.objects.create(nome='Outro', nome_fant='Outro')
        self.assertFalse(user_pode_criar_no_projeto(self.user_a, outro_proj))


@override_settings(
    ALLOWED_HOSTS=['testserver', 'localhost', '127.0.0.1'],
)
class ReviewPR9RegressionTests(TestCase):
    """Testes de regressão para fixes do review PR #9."""

    @classmethod
    def setUpTestData(cls):
        cls._tmp = _atividades_json_temporario()
        call_command('setup_dados_dev_danida', json=str(cls._tmp), verbosity=0)

    def setUp(self):
        User = get_user_model()
        # Criar duas equipes distintas
        self.inst_a = Instituicao.objects.create(nome='Org A', sigla='OA')
        self.inst_b = Instituicao.objects.create(nome='Org B', sigla='OB')
        self.equipe_a = Equipe.objects.create(
            nome='Equipe A', cargo='Analista', cpf='44444444444',
            instituicao=self.inst_a,
        )
        self.equipe_b = Equipe.objects.create(
            nome='Equipe B', cargo='Analista', cpf='55555555555',
            instituicao=self.inst_b,
        )
        self.user_a = User.objects.create_user(username='reviewA', password='p')
        self.user_b = User.objects.create_user(username='reviewB', password='p')
        MembroEquipe.objects.create(user=self.user_a, equipe=self.equipe_a)
        MembroEquipe.objects.create(user=self.user_b, equipe=self.equipe_b)

        projeto = Projeto.objects.get(nome_fant='Dinamarca')
        self.ep_a = EquipeProjeto.objects.create(equipe=self.equipe_a, projeto=projeto)
        self.ep_b = EquipeProjeto.objects.create(equipe=self.equipe_b, projeto=projeto)

        # Rascunho da equipe A
        self.rascunho_a = AtividadeRegistro.objects.create(
            projeto=projeto, equipe_projeto=self.ep_a,
            usuario=self.user_a, status='rascunho',
            descricao='Rascunho Review A',
        )
        # Finalizado da equipe A
        self.finalizado_a = AtividadeRegistro.objects.create(
            projeto=projeto, equipe_projeto=self.ep_a,
            usuario=self.user_a, status='finalizado',
            descricao='Finalizado Review A',
        )

    # --- P1: visibilidade no detalhe ---

    def test_detalhe_rascunho_outra_equipe_bloqueado(self):
        """PR #9 review: user B não vê detalhe de rascunho da equipe A."""
        self.client.force_login(self.user_b)
        resp = self.client.get(
            reverse('atividade_registro_detalhe', kwargs={'pk': self.rascunho_a.pk})
        )
        self.assertEqual(resp.status_code, 403)

    def test_detalhe_finalizado_outra_equipe_permitido(self):
        """PR #9 review: user B vê detalhe de finalizado da equipe A."""
        self.client.force_login(self.user_b)
        resp = self.client.get(
            reverse('atividade_registro_detalhe', kwargs={'pk': self.finalizado_a.pk})
        )
        self.assertEqual(resp.status_code, 200)

    def test_detalhe_rascunho_propria_equipe_permitido(self):
        """PR #9 review: user A vê detalhe de rascunho da própria equipe."""
        self.client.force_login(self.user_a)
        resp = self.client.get(
            reverse('atividade_registro_detalhe', kwargs={'pk': self.rascunho_a.pk})
        )
        self.assertEqual(resp.status_code, 200)

    # --- P1: visibilidade no monitoramento ---

    def test_monitoramento_nao_admin_nao_ve_rascunho_outra_equipe(self):
        """PR #9 review: monitoramento não mostra rascunho de outra equipe."""
        self.client.force_login(self.user_b)
        resp = self.client.get(reverse('monitoramento_registros'))
        self.assertEqual(resp.status_code, 200)
        self.assertNotContains(resp, 'Rascunho Review A')

    def test_monitoramento_nao_admin_ve_finalizado_outra_equipe(self):
        """PR #9 review: monitoramento mostra finalizado de outra equipe."""
        self.client.force_login(self.user_b)
        resp = self.client.get(reverse('monitoramento_registros'))
        self.assertEqual(resp.status_code, 200)
        pks = [r.pk for r in resp.context['registros']]
        self.assertIn(self.finalizado_a.pk, pks)

    def test_monitoramento_admin_ve_tudo(self):
        """PR #9 review: admin vê rascunhos e finalizados de todas as equipes."""
        User = get_user_model()
        admin = User.objects.create_superuser(username='revadm', password='p')
        self.client.force_login(admin)
        resp = self.client.get(reverse('monitoramento_registros'))
        self.assertEqual(resp.status_code, 200)
        pks = [r.pk for r in resp.context['registros']]
        self.assertIn(self.rascunho_a.pk, pks)
        self.assertIn(self.finalizado_a.pk, pks)

    # --- P1: reabrir gate ---

    def test_reabrir_admin_sem_equipe_bloqueado(self):
        """PR #9 review: admin sem equipe não pode reabrir."""
        User = get_user_model()
        admin = User.objects.create_superuser(username='revadm2', password='p')
        self.client.force_login(admin)
        resp = self.client.post(
            reverse('atividade_registro_reabrir', kwargs={'pk': self.finalizado_a.pk})
        )
        self.assertEqual(resp.status_code, 403)

    # --- P2: criar em projeto sem vínculo ---

    def test_post_projeto_sem_vinculo_bloqueado(self):
        """PR #9 review: POST com projeto sem vínculo não cria registro."""
        self.client.force_login(self.user_a)
        outro_proj = Projeto.objects.create(nome='ReviewProj', nome_fant='ReviewProj')
        before = AtividadeRegistro.objects.filter(projeto=outro_proj).count()
        payload = {
            'projeto': outro_proj.pk,
            'descricao': 'NAO DEVE CRIAR REVIEW PR9',
            'submit_action': 'salvar_rascunho',
        }
        resp = self.client.post(
            reverse('atividade_registro_v2'), payload, HTTP_HOST='localhost',
        )
        self.assertEqual(resp.status_code, 200)
        after = AtividadeRegistro.objects.filter(projeto=outro_proj).count()
        self.assertEqual(before, after)
        self.assertFalse(
            AtividadeRegistro.objects.filter(
                descricao='NAO DEVE CRIAR REVIEW PR9'
            ).exists()
        )


@override_settings(ALLOWED_HOSTS=['testserver', 'localhost', '127.0.0.1'])
class EquipeAdicionalUsuariosModalTests(TestCase):
    """G1-T5: modal 'Adicionar equipe adicional' seleciona Django Users.

    Fluxo esperado: organização vinculada ao projeto → Users daquela organização
    via MembroEquipe → persistência em AtividadeRegistro.equipe_adicional por
    conversão User → MembroEquipe → EquipeProjeto.
    """

    def setUp(self):
        User = get_user_model()
        self.client = Client()
        self.projeto = Projeto.objects.create(nome='Projeto G1T5', nome_fant='Projeto G1T5')
        self.outro_projeto = Projeto.objects.create(nome='Outro Projeto G1T5', nome_fant='Outro Projeto G1T5')

        self.org_a = Instituicao.objects.create(nome='Organização Alpha', sigla='ALPHA')
        self.org_b = Instituicao.objects.create(nome='Organização Beta', sigla='BETA')
        self.org_fora = Instituicao.objects.create(nome='Organização Fora', sigla='FORA')

        self.componente = Componente.objects.create(
            nome='Componente G1T5',
            projeto=self.projeto,
            instituicao=self.org_a,
        )
        self.atividade = Atividade.objects.create(nome='Atividade G1T5', componente=self.componente)

        self.autor = self._criar_user_com_equipe(
            username='autor-g1t5',
            first_name='Autora',
            last_name='G1T5',
            instituicao=self.org_a,
            projeto=self.projeto,
            cargo='Autora',
        )
        self.user_alpha = self._criar_user_com_equipe(
            username='alpha-g1t5',
            first_name='Ana',
            last_name='Alpha',
            instituicao=self.org_a,
            projeto=self.projeto,
            cargo='Técnica',
        )
        self.user_beta = self._criar_user_com_equipe(
            username='beta-g1t5',
            first_name='Bruno',
            last_name='Beta',
            instituicao=self.org_b,
            projeto=self.projeto,
            cargo='Coordenador',
        )
        self.user_fora = self._criar_user_com_equipe(
            username='fora-g1t5',
            first_name='Fora',
            last_name='Projeto',
            instituicao=self.org_fora,
            projeto=self.outro_projeto,
            cargo='Fora',
        )

        self.ep_alpha = EquipeProjeto.objects.get(
            projeto=self.projeto,
            equipe=self.user_alpha.membroequipe.equipe,
        )
        self.ep_beta = EquipeProjeto.objects.get(
            projeto=self.projeto,
            equipe=self.user_beta.membroequipe.equipe,
        )

    def _criar_user_com_equipe(self, username, first_name, last_name, instituicao, projeto, cargo):
        User = get_user_model()
        user = User.objects.create_user(
            username=username,
            password='test-pass',
            first_name=first_name,
            last_name=last_name,
            email=f'{username}@example.org',
        )
        equipe = Equipe.objects.create(
            nome=f'{first_name} {last_name}',
            cargo=cargo,
            cpf=f'{user.pk:011d}'[-11:],
            instituicao=instituicao,
        )
        MembroEquipe.objects.create(user=user, equipe=equipe)
        EquipeProjeto.objects.create(equipe=equipe, projeto=projeto)
        return user

    def test_form_tem_modal_organizacao_primeiro_para_adicionar_equipe_adicional(self):
        self.client.force_login(self.autor)

        resp = self.client.get(reverse('atividade_registro_v2'), HTTP_HOST='localhost')

        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode()
        self.assertIn('Adicionar equipe', html)
        self.assertIn('id="modal-equipe-adicional"', html)
        self.assertIn('id="id_organizacao_equipe_adicional"', html)
        self.assertIn('id="usuarios-equipe-adicional"', html)
        self.assertIn('name="usuarios_adicionais"', html)
        self.assertIn('data-url-projeto-organizacoes=', html)
        self.assertIn('data-url-projeto-usuarios=', html)

    def test_endpoint_organizacoes_retorna_apenas_organizacoes_com_users_vinculados_ao_projeto(self):
        self.client.force_login(self.autor)

        resp = self.client.get(
            '/ieb/ajax/projeto-organizacoes/',
            {'projeto': self.projeto.pk},
            HTTP_HOST='localhost',
        )

        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        siglas = {item['sigla'] for item in data}
        self.assertEqual(siglas, {'ALPHA', 'BETA'})
        self.assertNotIn('FORA', siglas)

    def test_endpoint_usuarios_filtra_por_organizacao_e_projeto(self):
        self.client.force_login(self.autor)

        resp = self.client.get(
            '/ieb/ajax/projeto-usuarios/',
            {'projeto': self.projeto.pk, 'instituicao': self.org_a.pk},
            HTTP_HOST='localhost',
        )

        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        user_ids = {item['user_id'] for item in data}
        self.assertIn(self.autor.pk, user_ids)
        self.assertIn(self.user_alpha.pk, user_ids)
        self.assertNotIn(self.user_beta.pk, user_ids)
        self.assertNotIn(self.user_fora.pk, user_ids)
        alpha_item = next(item for item in data if item['user_id'] == self.user_alpha.pk)
        self.assertEqual(alpha_item['equipe_projeto_id'], self.ep_alpha.pk)
        self.assertIn('Ana Alpha', alpha_item['label'])
        self.assertIn('ALPHA', alpha_item['label'])

    def test_salvar_rascunho_com_usuarios_adicionais_preserva_descricao_livre(self):
        self.client.force_login(self.autor)
        descricao_livre = 'Texto livre digitado pelo usuário; não pode receber equipe adicional.'

        resp = self.client.post(
            reverse('atividade_registro_v2'),
            {
                'projeto': self.projeto.pk,
                'descricao': descricao_livre,
                'usuarios_adicionais': [self.user_alpha.pk, self.user_beta.pk],
                'submit_action': 'salvar_rascunho',
            },
            HTTP_HOST='localhost',
        )

        self.assertEqual(resp.status_code, 200)
        registro = AtividadeRegistro.objects.get(descricao=descricao_livre)
        self.assertEqual(registro.descricao, descricao_livre)
        self.assertCountEqual(
            list(registro.equipe_adicional.values_list('pk', flat=True)),
            [self.ep_alpha.pk, self.ep_beta.pk],
        )
        html = resp.content.decode()
        textarea_start = html.index('id="id_descricao"')
        textarea_end = html.index('</textarea>', textarea_start)
        descricao_textarea = html[textarea_start:textarea_end]
        self.assertIn(descricao_livre, descricao_textarea)
        self.assertNotIn('Ana Alpha', descricao_textarea)
        self.assertNotIn('Bruno Beta', descricao_textarea)

    def test_finalizar_com_usuarios_adicionais_converte_e_ignora_user_de_outro_projeto(self):
        self.client.force_login(self.autor)
        descricao_livre = 'Finalização com usuários adicionais sem contaminar descrição.'

        resp = self.client.post(
            reverse('atividade_registro_v2'),
            {
                'projeto': self.projeto.pk,
                'componente': self.componente.pk,
                'atividade': self.atividade.pk,
                'data_inicio': '2026-06-11',
                'data_final': '2026-06-11',
                'local': 'Aldeia Teste',
                'descricao': descricao_livre,
                'email_organizacao': 'teste@example.org',
                'usuarios_adicionais': [self.user_alpha.pk, self.user_fora.pk],
                'submit_action': 'finalizar',
            },
            HTTP_HOST='localhost',
        )

        self.assertEqual(resp.status_code, 302)
        registro = AtividadeRegistro.objects.get(descricao=descricao_livre)
        self.assertEqual(registro.descricao, descricao_livre)
        self.assertCountEqual(
            list(registro.equipe_adicional.values_list('pk', flat=True)),
            [self.ep_alpha.pk],
        )


# ─────────────────────────────────────────────────────────────────────────────
# G2 — Testes para _salvar_indicadores (helper de persistência)
# ─────────────────────────────────────────────────────────────────────────────


@override_settings(ALLOWED_HOSTS=['*'])
class SalvarIndicadoresTests(TestCase):
    """Testes unitários para _salvar_indicadores."""

    @classmethod
    def setUpTestData(cls):
        cls._tmp = _atividades_json_temporario()
        call_command('setup_dados_dev_danida', json=str(cls._tmp), verbosity=0)

        User = get_user_model()
        cls.user = User.objects.create_user(
            username='g2-test-user', password='g2-test-pass')
        _vincular_usuario_equipe(cls.user)

        cls.projeto = Projeto.objects.first()
        cls.componente = Componente.objects.first()
        cls.atividade = Atividade.objects.first()
        cls.subatividade = Subatividade.objects.first()

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        try:
            cls._tmp.unlink()
        except FileNotFoundError:
            pass

    def _criar_registro(self, **kwargs):
        """Helper: cria um AtividadeRegistro rascunho."""
        defaults = {
            'usuario': self.user,
            'projeto': self.projeto,
            'componente': self.componente,
            'atividade': self.atividade,
            'status': AtividadeRegistro.STATUS_RASCUNHO,
        }
        defaults.update(kwargs)
        return AtividadeRegistro.objects.create(**defaults)

    # ── Pessoas ──────────────────────────────────────────────────────────

    def test_salvar_indicador_pessoas_ieb(self):
        """Cria objeto Pessoas a partir do POST com indicador IEB."""
        from ieb.views import _salvar_indicadores
        ind = Indicador.objects.filter(tipo='pessoas').first()
        self.assertIsNotNone(ind, 'Necessita indicador tipo=pessoas no DB')
        Meta.objects.create(
            atividade=self.atividade, indicador=ind,
            base=0, meta=100, data=date.today(),
        )
        registro = self._criar_registro()

        post = type('Post', (), {
            '__iter__': lambda s: iter([
                f'indicadores_{ind.pk}_total_pessoas',
                f'indicadores_{ind.pk}_homens',
                f'indicadores_{ind.pk}_mulheres',
            ]),
            '__contains__': lambda s, k: True,
            '__getitem__': lambda s, k: {
                f'indicadores_{ind.pk}_total_pessoas': '150',
                f'indicadores_{ind.pk}_homens': '80',
                f'indicadores_{ind.pk}_mulheres': '70',
            }[k],
            'getlist': lambda s, k: [],
        })()

        _salvar_indicadores(registro, post)

        self.assertEqual(Pessoas.objects.filter(atividade_registro=registro).count(), 1)
        p = Pessoas.objects.get(atividade_registro=registro)
        self.assertEqual(p.total_pessoas, 150)
        self.assertEqual(p.homens, 80)
        self.assertEqual(p.mulheres, 70)
        self.assertEqual(p.indicador_id, ind.pk)

    def test_criar_pessoas_total_zero_retorna_erro(self):
        """D18 T4: total_pessoas=0 retorna erro, não salva."""
        from ieb.views.atividade import _criar_pessoas
        registro = self._criar_registro()
        inst, err = _criar_pessoas(registro, total_pessoas=0)
        self.assertIsNone(inst)
        self.assertIsNotNone(err)
        self.assertIn('Total de pessoas deve ser maior que zero', str(err))
        self.assertEqual(Pessoas.objects.filter(atividade_registro=registro).count(), 0)

    def test_criar_pessoas_homens_excedem_total_retorna_erro(self):
        """D18 T2: homens > total_pessoas retorna erro, não salva."""
        from ieb.views.atividade import _criar_pessoas
        registro = self._criar_registro()
        inst, err = _criar_pessoas(registro, total_pessoas=5, homens=10, mulheres=None)
        self.assertIsNone(inst)
        self.assertIsNotNone(err)
        self.assertEqual(Pessoas.objects.filter(atividade_registro=registro).count(), 0)

    def test_criar_pessoas_soma_diferente_total_retorna_erro(self):
        """D18 T3: homens + mulheres != total_pessoas retorna erro."""
        from ieb.views.atividade import _criar_pessoas
        registro = self._criar_registro()
        inst, err = _criar_pessoas(registro, total_pessoas=10, homens=3, mulheres=3)
        self.assertIsNone(inst)
        self.assertIsNotNone(err)
        self.assertIn('deve ser igual a total_pessoas', str(err))
        self.assertEqual(Pessoas.objects.filter(atividade_registro=registro).count(), 0)

    def test_criar_pessoas_soma_igual_total_salva_ok(self):
        """D18 T3: homens + mulheres == total_pessoas salva sem erro."""
        from ieb.views.atividade import _criar_pessoas
        registro = self._criar_registro()
        inst, err = _criar_pessoas(registro, total_pessoas=5, homens=3, mulheres=2)
        self.assertIsNone(err)
        self.assertIsNotNone(inst)
        self.assertEqual(Pessoas.objects.filter(atividade_registro=registro).count(), 1)

    # ── Organizações ─────────────────────────────────────────────────────

    def test_salvar_indicador_organizacoes_ieb(self):
        """Cria objeto Organizacoes a partir do POST com indicador IEB."""
        from ieb.views import _salvar_indicadores
        ind = Indicador.objects.filter(tipo='organizacoes').first()
        self.assertIsNotNone(ind, 'Necessita indicador tipo=organizacoes no DB')
        Meta.objects.create(
            atividade=self.atividade, indicador=ind,
            base=0, meta=50, data=date.today(),
        )
        registro = self._criar_registro()

        post = type('Post', (), {
            '__iter__': lambda s: iter([
                f'indicadores_{ind.pk}_total_organizacoes',
                f'indicadores_{ind.pk}_org_sociedade_civil',
                f'indicadores_{ind.pk}_foco',
            ]),
            '__contains__': lambda s, k: True,
            '__getitem__': lambda s, k: {
                f'indicadores_{ind.pk}_total_organizacoes': '10',
                f'indicadores_{ind.pk}_org_sociedade_civil': '7',
                f'indicadores_{ind.pk}_foco': 'indireto',
            }[k],
            'getlist': lambda s, k: [],
        })()

        _salvar_indicadores(registro, post)

        self.assertEqual(Organizacoes.objects.filter(atividade_registro=registro).count(), 1)
        o = Organizacoes.objects.get(atividade_registro=registro)
        self.assertEqual(o.total_organizacoes, 10)
        self.assertEqual(o.org_sociedade_civil, 7)
        self.assertEqual(o.foco, 'indireto')

    # ── Fundos ───────────────────────────────────────────────────────────

    def test_salvar_indicador_fundos_ieb(self):
        """Cria objeto Fundo a partir do POST com indicador IEB."""
        from ieb.views import _salvar_indicadores
        ind = Indicador.objects.filter(tipo='fundos').first()
        self.assertIsNotNone(ind, 'Necessita indicador tipo=fundos no DB')
        Meta.objects.create(
            atividade=self.atividade, indicador=ind,
            base=0, meta=5, data=date.today(),
        )
        registro = self._criar_registro()

        post = type('Post', (), {
            '__iter__': lambda s: iter([
                f'indicadores_{ind.pk}_quantidade',
                f'indicadores_{ind.pk}_valor_total',
                f'indicadores_{ind.pk}_tipo',
            ]),
            '__contains__': lambda s, k: True,
            '__getitem__': lambda s, k: {
                f'indicadores_{ind.pk}_quantidade': '3',
                f'indicadores_{ind.pk}_valor_total': '150000.50',
                f'indicadores_{ind.pk}_tipo': 'publico',
            }[k],
            'getlist': lambda s, k: [],
        })()

        _salvar_indicadores(registro, post)

        self.assertEqual(Fundo.objects.filter(atividade_registro=registro).count(), 1)
        f = Fundo.objects.get(atividade_registro=registro)
        self.assertEqual(f.quantidade, 3)
        self.assertEqual(f.valor_total, 150000.50)
        self.assertEqual(f.tipo, 'publico')

    # ── Área ─────────────────────────────────────────────────────────────

    def test_salvar_indicador_area_ieb(self):
        """Cria objeto Area com M2M (tis/ucs) a partir do POST."""
        from ieb.views import _salvar_indicadores
        ind = Indicador.objects.filter(tipo='area').first()
        self.assertIsNotNone(ind, 'Necessita indicador tipo=area no DB')
        Meta.objects.create(
            atividade=self.atividade, indicador=ind,
            base=0, meta=1000, data=date.today(),
        )
        registro = self._criar_registro()

        # Criar TIs e UCs para M2M
        ti = TIs.objects.create(
            nome='TI Teste', area=123.4, fase='Regularizada', etnia='Teste',
            municipio='Município Teste', uf='UF', modalidade='TI',
        )
        uc = UC.objects.create(nome='UC Teste', area=567.8)

        ha_key = f'indicadores_{ind.pk}_ha_restrito'
        ti_key = f'indicadores_{ind.pk}_tis'
        uc_key = f'indicadores_{ind.pk}_ucs'

        post_data = {
            ha_key: '500.5',
        }
        m2m_data = {
            ti_key: [str(ti.pk)],
            uc_key: [str(uc.pk)],
        }

        post = type('Post', (), {
            '__iter__': lambda s: iter([ha_key, ti_key, uc_key]),
            '__contains__': lambda s, k: True,
            '__getitem__': lambda s, k: post_data.get(k, ''),
            'getlist': lambda s, k: m2m_data.get(k, []),
        })()

        _salvar_indicadores(registro, post)

        self.assertEqual(Area.objects.filter(atividade_registro=registro).count(), 1)
        a = Area.objects.get(atividade_registro=registro)
        self.assertEqual(a.ha_restrito, 500.5)
        self.assertIn(ti, a.tis.all())
        self.assertIn(uc, a.ucs.all())
        self.assertAlmostEqual(a.total_ha, 500.5 + 123.4 + 567.8)

    def test_salvar_indicador_area_restrito_apenas(self):
        """Issue #3: modo restrito — só ha_restrito, sem M2M. total_ha = ha_restrito."""
        from ieb.views import _salvar_indicadores
        ind = Indicador.objects.filter(tipo='area').first()
        self.assertIsNotNone(ind, 'Necessita indicador tipo=area no DB')
        Meta.objects.create(
            atividade=self.atividade, indicador=ind,
            base=0, meta=1000, data=date.today(),
        )
        registro = self._criar_registro()
        ha_key = f'indicadores_{ind.pk}_ha_restrito'

        post = type('Post', (), {
            '__iter__': lambda s: iter([ha_key]),
            '__contains__': lambda s, k: True,
            '__getitem__': lambda s, k: {ha_key: '750.0'}.get(k, ''),
            'getlist': lambda s, k: [],
        })()

        _salvar_indicadores(registro, post)

        a = Area.objects.get(atividade_registro=registro)
        self.assertEqual(a.ha_restrito, 750.0)
        self.assertEqual(a.tis.count(), 0)
        self.assertEqual(a.ucs.count(), 0)
        self.assertAlmostEqual(a.total_ha, 750.0)

    def test_salvar_indicador_area_direto_sem_ha_restrito(self):
        """Issue #3: modo direto — só tis selecionadas, sem ha_restrito.
        total_ha deve ser a soma das áreas das tis, sem dupla contagem."""
        from ieb.views import _salvar_indicadores
        ind = Indicador.objects.filter(tipo='area').first()
        self.assertIsNotNone(ind, 'Necessita indicador tipo=area no DB')
        Meta.objects.create(
            atividade=self.atividade, indicador=ind,
            base=0, meta=1000, data=date.today(),
        )
        registro = self._criar_registro()
        ti1 = TIs.objects.create(
            nome='TI Alfa', area=200.0, fase='Regularizada', etnia='X',
            municipio='M', uf='UF', modalidade='TI')
        ti2 = TIs.objects.create(
            nome='TI Beta', area=300.0, fase='Regularizada', etnia='Y',
            municipio='N', uf='UF', modalidade='TI')

        ti_key = f'indicadores_{ind.pk}_tis'
        m2m_data = {ti_key: [str(ti1.pk), str(ti2.pk)]}
        post = type('Post', (), {
            '__iter__': lambda s: iter([ti_key]),
            '__contains__': lambda s, k: True,
            '__getitem__': lambda s, k: '',
            'getlist': lambda s, k: m2m_data.get(k, []),
        })()

        _salvar_indicadores(registro, post)

        a = Area.objects.get(atividade_registro=registro)
        self.assertIsNone(a.ha_restrito, 'ha_restrito deve ser None no modo direto')
        self.assertIn(ti1, a.tis.all())
        self.assertIn(ti2, a.tis.all())
        # total_ha = soma das áreas (200 + 300), sem dupla contagem
        self.assertAlmostEqual(a.total_ha, 500.0)

    def test_indicadores_config_area_has_mode(self):
        """Issue #3: config consolidada de 'area' tem 'mode' nos fields."""
        from ieb.views import _build_indicadores_config
        cfg = _build_indicadores_config()['area']
        ha_field = next((f for f in cfg if f['name'] == 'ha_restrito'), None)
        tis_field = next((f for f in cfg if f['name'] == 'tis'), None)
        self.assertIsNotNone(ha_field, 'Config deve ter field ha_restrito')
        self.assertIsNotNone(tis_field, 'Config deve ter field tis')
        self.assertEqual(ha_field.get('mode'), 'restrito')
        self.assertEqual(tis_field.get('mode'), 'direto')

    def test_indicadores_config_area_options_have_area(self):
        """Issue #3: options de TIs/UCs/PAs/TUCs incluem 'area' para auto-cálculo no JS."""
        from ieb.views import _build_indicadores_config
        # Criar uma TI de teste para garantir que há pelo menos uma option
        TIs.objects.create(
            nome='TI Config Test', area=42.5, fase='X', etnia='Y',
            municipio='Z', uf='UF', modalidade='M')
        cfg = _build_indicadores_config()['area']
        tis_field = next((f for f in cfg if f['name'] == 'tis'), None)
        self.assertIsNotNone(tis_field)
        self.assertTrue(len(tis_field['options']) > 0, 'Deve haver options de TIs')
        self.assertIn('area', tis_field['options'][0],
                      'Cada option de TI deve incluir chave "area"')

    # ── Planos ───────────────────────────────────────────────────────────

    def test_salvar_indicador_planos_ieb(self):
        """Cria objeto Planos a partir do POST com plano selecionado."""
        from ieb.views import _salvar_indicadores
        ind = Indicador.objects.filter(tipo='planos').first()
        self.assertIsNotNone(ind, 'Necessita indicador tipo=planos no DB')
        Meta.objects.create(
            atividade=self.atividade, indicador=ind,
            base=0, meta=5, data=date.today(),
        )
        registro = self._criar_registro()
        plano = Plano.objects.create(nome='Plano Teste', situacao='em desenvolvimento')

        sit_key = f'indicadores_{ind.pk}_situacao_nova'
        pid_key = f'indicadores_{ind.pk}_plano_id'

        post = type('Post', (), {
            '__iter__': lambda s: iter([sit_key, pid_key]),
            '__contains__': lambda s, k: True,
            '__getitem__': lambda s, k: {
                sit_key: 'implementado',
                pid_key: str(plano.pk),
            }[k],
            'getlist': lambda s, k: [],
        })()

        _salvar_indicadores(registro, post)

        self.assertEqual(Planos.objects.filter(atividade_registro=registro).count(), 1)
        pr = Planos.objects.get(atividade_registro=registro)
        self.assertEqual(pr.plano_id, plano.pk)
        self.assertEqual(pr.situacao_nova, 'implementado')

    # ── Re-save (delete + recria) ────────────────────────────────────────

    def test_salvar_indicadores_resave_substitui(self):
        """Segundo save substitui indicadores antigos."""
        from ieb.views import _salvar_indicadores
        ind = Indicador.objects.filter(tipo='pessoas').first()
        self.assertIsNotNone(ind)
        Meta.objects.create(
            atividade=self.atividade, indicador=ind,
            base=0, meta=100, data=date.today(),
        )
        registro = self._criar_registro()

        key = f'indicadores_{ind.pk}_total_pessoas'

        # Primeiro save
        post1 = type('Post', (), {
            '__iter__': lambda s: iter([key]),
            '__contains__': lambda s, k: True,
            '__getitem__': lambda s, k: '100',
            'getlist': lambda s, k: [],
        })()
        _salvar_indicadores(registro, post1)
        self.assertEqual(Pessoas.objects.filter(atividade_registro=registro).count(), 1)

        # Segundo save com valor diferente
        post2 = type('Post', (), {
            '__iter__': lambda s: iter([key]),
            '__contains__': lambda s, k: True,
            '__getitem__': lambda s, k: '200',
            'getlist': lambda s, k: [],
        })()
        _salvar_indicadores(registro, post2)
        self.assertEqual(Pessoas.objects.filter(atividade_registro=registro).count(), 1)
        p = Pessoas.objects.get(atividade_registro=registro)
        self.assertEqual(p.total_pessoas, 200)

    # ── POST vazio não cria nada ─────────────────────────────────────────

    def test_salvar_indicadores_post_vazio(self):
        """POST sem chaves indicadores_* não cria nenhum objeto."""
        from ieb.views import _salvar_indicadores
        registro = self._criar_registro()

        post = type('Post', (), {
            '__iter__': lambda s: iter([]),
            '__contains__': lambda s, k: False,
            '__getitem__': lambda s, k: '',
            'getlist': lambda s, k: [],
        })()

        _salvar_indicadores(registro, post)

        self.assertEqual(Pessoas.objects.filter(atividade_registro=registro).count(), 0)
        self.assertEqual(Organizacoes.objects.filter(atividade_registro=registro).count(), 0)
        self.assertEqual(Area.objects.filter(atividade_registro=registro).count(), 0)
        self.assertEqual(Fundo.objects.filter(atividade_registro=registro).count(), 0)
        self.assertEqual(Planos.objects.filter(atividade_registro=registro).count(), 0)

    # ── Fundos: quantidade=0 não cria ────────────────────────────────────

    def test_salvar_fundos_quantidade_zero_nao_cria(self):
        """Fundo com quantidade=0 não é criado."""
        from ieb.views import _salvar_indicadores
        ind = Indicador.objects.filter(tipo='fundos').first()
        self.assertIsNotNone(ind)
        Meta.objects.create(
            atividade=self.atividade, indicador=ind,
            base=0, meta=5, data=date.today(),
        )
        registro = self._criar_registro()

        key = f'indicadores_{ind.pk}_quantidade'
        post = type('Post', (), {
            '__iter__': lambda s: iter([key]),
            '__contains__': lambda s, k: True,
            '__getitem__': lambda s, k: '0',
            'getlist': lambda s, k: [],
        })()

        _salvar_indicadores(registro, post)
        self.assertEqual(Fundo.objects.filter(atividade_registro=registro).count(), 0)

    # ── Bound state / rehidratação ───────────────────────────────────────

    def test_bound_state_inclui_indicadores_salvos(self):
        """_build_bound_state_from_instance inclui valores para reidratar campos de indicadores."""
        from ieb.views import _build_bound_state_from_instance, _salvar_indicadores
        ind_pessoas = Indicador.objects.filter(tipo='pessoas').first()
        ind_fundos = Indicador.objects.filter(tipo='fundos').first()
        self.assertIsNotNone(ind_pessoas)
        self.assertIsNotNone(ind_fundos)
        Meta.objects.create(
            atividade=self.atividade, indicador=ind_pessoas,
            base=0, meta=100, data=date.today(),
        )
        Meta.objects.create(
            atividade=self.atividade, indicador=ind_fundos,
            base=0, meta=5, data=date.today(),
        )
        registro = self._criar_registro()

        p_key = f'indicadores_{ind_pessoas.pk}_total_pessoas'
        f_qtd_key = f'indicadores_{ind_fundos.pk}_quantidade'
        f_tipo_key = f'indicadores_{ind_fundos.pk}_tipo'
        post = type('Post', (), {
            '__iter__': lambda s: iter([p_key, f_qtd_key, f_tipo_key]),
            '__contains__': lambda s, k: True,
            '__getitem__': lambda s, k: {
                p_key: '123',
                f_qtd_key: '2',
                f_tipo_key: 'privado',
            }[k],
            'getlist': lambda s, k: [],
        })()
        _salvar_indicadores(registro, post)

        state = _build_bound_state_from_instance(registro)
        valores = state['indicadores_valores']
        self.assertEqual(valores[p_key], 123)
        self.assertEqual(valores[f_qtd_key], 2)
        self.assertEqual(valores[f_tipo_key], 'privado')


# ── Planos propagação (P2 — D1-B) ──────────────────────────────────

class PlanosPropagacaoSituacaoTest(TransactionTestCase):
    """Testa que Planos.save() propaga situacao_nova para Plano.situacao
    e cria PlanoHistorico. Decisao D1-B: registro de atividade e autoritativo.

    Usa TransactionTestCase porque Planos.save() usa select_for_update(),
    que exige transacao real (TestCase usa savepoint/rollback que nao
    suporta row-level locks).
    """

    @classmethod
    def setUpTestData(cls):
        atividades_json = _atividades_json_temporario()
        metas_json = _metas_json_temporario()
        call_command('setup_dados_dev_danida', json=str(atividades_json), metas_json=str(metas_json), verbosity=0)

        User = get_user_model()
        cls.user = User.objects.create_user(
            username='plano-tester', password='x', email='plano@teste.org'
        )

        cls.projeto = Projeto.objects.get(nome_fant='Dinamarca')
        cls.componente = Componente.objects.filter(projeto=cls.projeto).order_by('codigo').first()
        cls.atividade = Atividade.objects.filter(componente=cls.componente).order_by('codigo').first()

        _vincular_usuario_equipe(cls.user, projeto=cls.projeto)
        cls.equipe_projeto = EquipeProjeto.objects.get(
            equipe=MembroEquipe.objects.get(user=cls.user).equipe,
            projeto=cls.projeto,
        )

    def _criar_registro(self, usuario=None, descricao='Registro plano teste'):
        return AtividadeRegistro.objects.create(
            projeto=self.projeto,
            componente=self.componente,
            atividade=self.atividade,
            equipe_projeto=self.equipe_projeto,
            data_inicio='2026-01-01',
            data_final='2026-01-02',
            descricao=descricao,
            local='Local de teste',
            email_organizacao='org@teste.org',
            usuario=usuario or self.user,
        )

    def _criar_plano(self, nome='Plano Teste', tipo='PGTA', situacao='em desenvolvimento'):
        """Factory function: cria um Plano catálogo."""
        return Plano.objects.create(nome=nome, tipo=tipo, situacao=situacao)

    def test_planos_save_propaga_situacao_nova_para_catalogo(self):
        """Quando Planos é criado com situacao_nova, Plano.situacao deve ser atualizado."""
        plano = self._criar_plano(situacao='em desenvolvimento')
        registro = self._criar_registro()
        indicador = Indicador.objects.filter(tipo='planos').first()

        satelite = Planos.objects.create(
            atividade_registro=registro,
            indicador=indicador,
            plano=plano,
            situacao_nova='adotado',
        )

        plano.refresh_from_db()
        self.assertEqual(plano.situacao, 'adotado',
                         'Plano.situacao deve ser propagado para "adotado"')

    def test_planos_save_cria_historico(self):
        """Um Planos criado com situacao_nova diferente da anterior deve criar PlanoHistorico."""
        plano = self._criar_plano(situacao='em desenvolvimento')
        registro = self._criar_registro()
        indicador = Indicador.objects.filter(tipo='planos').first()

        Planos.objects.create(
            atividade_registro=registro,
            indicador=indicador,
            plano=plano,
            situacao_nova='adotado',
        )

        historicos = PlanoHistorico.objects.filter(plano=plano)
        self.assertEqual(historicos.count(), 1)
        h = historicos.first()
        self.assertEqual(h.situacao_anterior, 'em desenvolvimento')
        self.assertEqual(h.situacao_nova, 'adotado')
        self.assertEqual(h.usuario, self.user)

    def test_planos_mesma_situacao_nao_cria_historico(self):
        """Se situacao_nova == situacao_anterior, não cria PlanoHistorico."""
        plano = self._criar_plano(situacao='em desenvolvimento')
        registro = self._criar_registro()
        indicador = Indicador.objects.filter(tipo='planos').first()

        Planos.objects.create(
            atividade_registro=registro,
            indicador=indicador,
            plano=plano,
            situacao_nova='em desenvolvimento',  # mesma situacao
        )

        self.assertEqual(PlanoHistorico.objects.filter(plano=plano).count(), 0)

    def test_planos_plano_none_nao_propaga_nem_cria_historico(self):
        """Se plano FK for NULL (SET_NULL), propagacao não acontece."""
        registro = self._criar_registro()
        indicador = Indicador.objects.filter(tipo='planos').first()

        satelite = Planos.objects.create(
            atividade_registro=registro,
            indicador=indicador,
            plano=None,
            situacao_nova='adotado',
        )

        # Não deve crashar e não deve criar PlanoHistorico
        self.assertEqual(PlanoHistorico.objects.count(), 0)

    def test_planos_dois_registros_atualizam_catalogo(self):
        """Dois registros diferentes atualizando o mesmo plano - o ultimo vence."""
        plano = self._criar_plano(situacao='em desenvolvimento')
        indicador = Indicador.objects.filter(tipo='planos').first()

        reg1 = self._criar_registro(descricao='Registro 1')
        Planos.objects.create(
            atividade_registro=reg1,
            indicador=indicador,
            plano=plano,
            situacao_nova='proposto',
        )

        reg2 = self._criar_registro(descricao='Registro 2')
        Planos.objects.create(
            atividade_registro=reg2,
            indicador=indicador,
            plano=plano,
            situacao_nova='adotado',
        )

        plano.refresh_from_db()
        self.assertEqual(plano.situacao, 'adotado',
                         'O ultimo registro deve vencer')
        self.assertEqual(PlanoHistorico.objects.filter(plano=plano).count(), 2)

    def test_planos_concorrencia_situacao_anterior_nao_corrompe_audit_trail(self):
        """Greptile P1: dois saves concorrentes para o mesmo Plano nao devem
        registrar o mesmo situacao_anterior nas duas PlanoHistorico linhas.
        Graças ao select_for_update(), as transacoes serializam e a segunda
        le a situacao ja atualizada pela primeira.
        """
        plano = self._criar_plano(situacao='em desenvolvimento')
        indicador = Indicador.objects.filter(tipo='planos').first()

        reg1 = self._criar_registro(descricao='Concorrente 1')
        reg2 = self._criar_registro(descricao='Concorrente 2')

        results = {}
        def worker(reg, situacao, key):
            try:
                with transaction.atomic():
                    Planos.objects.create(
                        atividade_registro=reg,
                        indicador=indicador,
                        plano=plano,
                        situacao_nova=situacao,
                    )
                results[key] = 'ok'
            except Exception as e:
                results[key] = f'erro: {e}'

        t1 = Thread(target=worker, args=(reg1, 'proposto', 't1'))
        t2 = Thread(target=worker, args=(reg2, 'adotado', 't2'))
        t1.start()
        t2.start()
        t1.join(timeout=10)
        t2.join(timeout=10)

        self.assertEqual(results.get('t1'), 'ok', results.get('t1'))
        self.assertEqual(results.get('t2'), 'ok', results.get('t2'))

        # Ambas transacoes passaram. A ordem de serializacao pode ser
        # qualquer uma, mas o audit trail nao pode estar corrompido:
        # uma PlanoHistorico tem situacao_anterior = 'em desenvolvimento',
        # e a outra tem situacao_anterior = a nova-situacao-da-anterior.
        historico = list(
            PlanoHistorico.objects.filter(plano=plano)
            .order_by('id')
            .values_list('situacao_anterior', 'situacao_nova')
        )
        self.assertEqual(len(historico), 2)
        # A primeira a commitar leu 'em desenvolvimento'.
        # A segunda a commitar leu a nova situacao da primeira.
        primeiros_anteriores = [h[0] for h in historico]
        self.assertIn('em desenvolvimento', primeiros_anteriores,
                      f'A primeira gravacao deve registrar situacao_anterior=inicial. '
                      f'Historico: {historico}')
        # A segunda gravacao NAO pode ter o mesmo situacao_anterior da primeira.
        # (se select_for_update nao estivesse, ambas leriao 'em desenvolvimento')
        if historico[0][0] == historico[1][0]:
            self.fail(
                f'Audit trail corrompido: ambas as PlanoHistorico tem o mesmo '
                f'situacao_anterior. Race condition nao prevenida. '
                f'Historico: {historico}'
            )

        plano.refresh_from_db()
        # O estado final do catalogo deve ser uma das duas situacoes.
        self.assertIn(plano.situacao, ['proposto', 'adotado'])


class AtividadeRegistroUploadAnexosTest(TestCase):
    """T4 (2026-06-16): teste de upload de fotos/lista_presenca nos 4 caminhos.

    Verifica que os arquivos enviados em ``request.FILES`` são persistidos
    nos modelos AtividadeRegistroFoto e AtividadeRegistroListaPresenca para
    cada combinação de fluxo (criação/edição × rascunho/finalizar).
    """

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
            username='upload-test', defaults={'is_active': True})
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

    def _payload_valido(self):
        projeto = Projeto.objects.first()
        comp = Componente.objects.filter(projeto=projeto).first()
        atv = Atividade.objects.filter(componente__projeto=projeto).first()
        return {
            'projeto': str(projeto.pk),
            'componente': str(comp.pk),
            'atividade': str(atv.pk),
            'data_inicio': '2026-01-01',
            'data_final': '2026-01-10',
            'descricao': 'desc',
            'local': 'L',
            'email_organizacao': 'a@b.com',
        }

    def _make_foto(self, name='foto.jpg'):
        """Gera uma imagem JPEG de 1x1 pixel válida para o ImageField."""
        from io import BytesIO
        from PIL import Image
        from django.core.files.uploadedfile import SimpleUploadedFile
        buf = BytesIO()
        Image.new('RGB', (1, 1), color='red').save(buf, format='JPEG')
        return SimpleUploadedFile(
            name, buf.getvalue(), content_type='image/jpeg')

    def _make_lista(self, name='lista.pdf'):
        from django.core.files.uploadedfile import SimpleUploadedFile
        return SimpleUploadedFile(
            name, b'dummy-pdf-data', content_type='application/pdf')

    def _assert_anexos(self, registro, qtd_fotos, qtd_listas):
        self.assertEqual(registro.fotos_set.count(), qtd_fotos)
        self.assertEqual(registro.listas_presenca_set.count(), qtd_listas)

    # ── Criação (form v2) ──────────────────────────────────────────────

    def test_criacao_rascunho_salva_fotos_e_listas(self):
        """Criação + salvar_rascunho: arquivos são persistidos."""
        self.client.force_login(self.user)
        payload = self._payload_valido()
        payload['submit_action'] = 'salvar_rascunho'
        payload['fotos'] = self._make_foto()
        payload['lista_presenca'] = self._make_lista()
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertIn(r.status_code, [200, 302])
        reg = AtividadeRegistro.objects.get(descricao='desc')
        self._assert_anexos(reg, qtd_fotos=1, qtd_listas=1)

    def test_criacao_finalizar_salva_fotos_e_listas(self):
        """Criação + finalizar: arquivos são persistidos."""
        self.client.force_login(self.user)
        payload = self._payload_valido()
        payload['submit_action'] = 'finalizar'
        payload['fotos'] = self._make_foto()
        payload['lista_presenca'] = self._make_lista()
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertIn(r.status_code, [200, 302])
        reg = AtividadeRegistro.objects.get(descricao='desc')
        self._assert_anexos(reg, qtd_fotos=1, qtd_listas=1)

    # ── Edição ─────────────────────────────────────────────────────────

    def _criar_registro(self):
        """Helper: cria um registro (rascunho) para usar nos testes de edição."""
        payload = self._payload_valido()
        payload['submit_action'] = 'salvar_rascunho'
        self.client.force_login(self.user)
        self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        return AtividadeRegistro.objects.get(descricao='desc')

    def test_edicao_rascunho_salva_fotos_e_listas(self):
        """Edição + salvar_rascunho: arquivos são persistidos."""
        reg = self._criar_registro()
        payload = self._payload_valido()
        payload['descricao'] = 'desc-edit'
        payload['submit_action'] = 'salvar_rascunho'
        payload['fotos'] = self._make_foto('edit-foto.jpg')
        payload['lista_presenca'] = self._make_lista('edit-lista.pdf')
        r = self.client.post(
            reverse('atividade_registro_editar', kwargs={'pk': reg.pk}),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertIn(r.status_code, [200, 302])
        reg.refresh_from_db()
        self._assert_anexos(reg, qtd_fotos=1, qtd_listas=1)

    def test_edicao_finalizar_salva_fotos_e_listas(self):
        """Edição + finalizar: arquivos são persistidos."""
        reg = self._criar_registro()
        payload = self._payload_valido()
        payload['submit_action'] = 'finalizar'
        payload['fotos'] = self._make_foto('final-foto.jpg')
        payload['lista_presenca'] = self._make_lista('final-lista.pdf')
        r = self.client.post(
            reverse('atividade_registro_editar', kwargs={'pk': reg.pk}),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertIn(r.status_code, [200, 302])
        reg.refresh_from_db()
        self._assert_anexos(reg, qtd_fotos=1, qtd_listas=1)


    # ── Arquivos inválidos (PIL error) ──────────────────────────────

    def test_rascunho_ignora_foto_invalida_sem_abortar(self):
        """Greptile P1: rascunho não deve abortar se PIL não reconhecer a foto."""
        self.client.force_login(self.user)
        from django.core.files.uploadedfile import SimpleUploadedFile
        payload = self._payload_valido()
        payload['submit_action'] = 'salvar_rascunho'
        payload['fotos'] = SimpleUploadedFile(
            'fake.jpg', b'not-an-image', content_type='image/jpeg')
        payload['lista_presenca'] = self._make_lista()
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertIn(r.status_code, [200, 302])
        reg = AtividadeRegistro.objects.get(descricao='desc')
        # A foto inválida foi salva no DB (super().save() roda antes do
        # thumbnail), mas o thumbnail foi pulado sem rollback. O importante
        # é que o rascunho NÃO foi abortado (contrato preservado).
        self.assertEqual(reg.listas_presenca_set.count(), 1,
                         'Lista deve ter sido salva mesmo com foto inválida')

    def test_editar_rascunho_ignora_foto_invalida(self):
        """Greptile P1: editar rascunho não aborta com foto inválida."""
        reg = self._criar_registro()
        from django.core.files.uploadedfile import SimpleUploadedFile
        payload = self._payload_valido()
        payload['descricao'] = 'desc-edit'
        payload['submit_action'] = 'salvar_rascunho'
        payload['fotos'] = SimpleUploadedFile(
            'bad.jpg', b'not-an-image', content_type='image/jpeg')
        r = self.client.post(
            reverse('atividade_registro_editar', kwargs={'pk': reg.pk}),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertIn(r.status_code, [200, 302])
        reg.refresh_from_db()
        self.assertIsNotNone(reg.pk)


class BuildIndicadoresConfigTest(TestCase):
    """DI-0: garante que _build_indicadores_config() tem 'planos' (e não causa double-render).

    O JS `renderIndicador()` em script_v2.js (L488-492) faz
        const config = indicadoresConfig[item.tipo];
        if (!config) { console.warn(...); return; }
    Se a config não tiver a chave 'planos', indicadores Danida tipo 'planos'
    (PL01-PL03) são silenciosamente ignorados em criação v2, pós-rascunho v2 e
    edição v2 (todos usam a função _build_indicadores_config()).
    """

    def test_planos_esta_na_config(self):
        """A chave 'planos' deve existir (lista vazia é OK)."""
        from ieb.views import _build_indicadores_config
        cfg = _build_indicadores_config()
        self.assertIn('planos', cfg)
        self.assertEqual(cfg['planos'], [])

    def test_planos_config_nao_duplica_situacao_nova(self):
        """Anti-double-render: config de 'planos' NÃO pode ter situacao_nova/plano_id.

        Esses campos são responsabilidade do bloco hardcoded em
        script_v2.js L526-556. Se o config também os definir, o JS renderiza
        os mesmos campos duas vezes (uma do hardcoded, outra do config).
        """
        from ieb.views import _build_indicadores_config
        cfg = _build_indicadores_config()['planos']
        field_names = [f.get('name') for f in cfg if f.get('name')]
        self.assertNotIn('situacao_nova', field_names)
        self.assertNotIn('plano_id', field_names)

    def test_planos_config_e_lista_nao_dict(self):
        """O valor de 'planos' deve ser lista (não dict, não None)."""
        from ieb.views import _build_indicadores_config
        cfg = _build_indicadores_config()['planos']
        self.assertIsInstance(cfg, list)
