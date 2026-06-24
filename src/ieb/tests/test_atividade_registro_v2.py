"""Testes extraídos de tests.py — Issue #6."""

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse
from ieb.models import (
    Atividade,
    AtividadeRegistro,
    Componente,
    EquipeProjeto,
    Projeto,
    Subatividade,
)
from .helpers import (
    ATIVIDADES_TEST_DATA,
    _atividades_json_temporario,
    _json_script,
    _metas_json_temporario,
    _vincular_usuario_equipe,
)

class AtividadeRegistroV2BotoesA1Test(TestCase):
    """A1 v2 (2026-06-10): confere que o template v2 tem os botões certos
    em cada etapa. Esses testes pegariam os bugs do smoke (botão só na Etapa 3)."""

    @classmethod
    def setUpTestData(cls):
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
            'submit_action': 'finalizar',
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
        # __file__ = src/ieb/tests/test_atividade_registro_v2.py
        # JS fica em src/ieb/static/ieb/js/v2/hydration.js (Issue #7)
        js_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            'static', 'ieb', 'js', 'v2', 'hydration.js',
        )
        with open(js_path, encoding='utf-8') as f:
            js_content = f.read()

        self.assertIn('hydrateBoundState', js_content)
        # 'form-bound-state' é o id do script no template (lido por readBoundState em utils.js)
        self.assertIn('readBoundState', js_content)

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
        # Issue #7: a tolerância está em v2/equipe-adicional.js
        # (loadAndSelectEquipe checa `if (!select) return`).
        js_path = os.path.join(
            os.path.dirname(os.path.dirname(__file__)),
            'static', 'ieb', 'js', 'v2', 'equipe-adicional.js',
        )
        with open(js_path, encoding='utf-8') as f:
            js_content = f.read()

        self.assertIn("getElementById('id_equipe_projeto')", js_content)
        self.assertIn('if (!select)', js_content)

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
            'descricao': 'Registro com equipe derivada automaticamente a partir do vinculo do usuario com o projeto.',
            'local': 'Local de teste',
            'email_organizacao': 'autor@example.org',
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)

        self.assertEqual(response.status_code, 302)
        registro = AtividadeRegistro.objects.get(descricao='Registro com equipe derivada automaticamente a partir do vinculo do usuario com o projeto.')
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
        self.assertContains(response, 'Preenchido por:')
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
            'descricao': 'Registro de user com MembroEquipe D2 com descricao suficientemente longa para passar validacao.',
            'local': 'Local de teste',
            'email_organizacao': 'autor@example.org',
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)

        self.assertEqual(response.status_code, 302)
        registro = AtividadeRegistro.objects.get(descricao='Registro de user com MembroEquipe D2 com descricao suficientemente longa para passar validacao.')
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
            'descricao': 'Registro com derivacao automatica de equipe_projeto a partir do vinculo do usuario.',
            'local': 'Local de teste',
            'email_organizacao': 'autor@example.org',
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)

        self.assertEqual(response.status_code, 302)
        registro = AtividadeRegistro.objects.get(descricao='Registro com derivacao automatica de equipe_projeto a partir do vinculo do usuario.')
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
            'descricao': 'Atividade de teste de autoria com descrição longa para validar tamanho mínimo exigido de oitenta caracteres.',
            'local': 'Local de teste',
            'email_organizacao': 'autor@example.org',
        }

        response = self.client.post(reverse('atividade_registro_v2'), payload)

        self.assertEqual(response.status_code, 302)
        registro = AtividadeRegistro.objects.get(descricao='Atividade de teste de autoria com descrição longa para validar tamanho mínimo exigido de oitenta caracteres.')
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





from .helpers import cleanup_temp_json_files

tearDownModule = cleanup_temp_json_files
