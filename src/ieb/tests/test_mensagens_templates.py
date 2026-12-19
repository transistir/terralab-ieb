"""Issue #69 — mensagens do Django no detalhe e no portal (etapa RED).

Cobre T1–T10 e T13–T15 do plano (/tmp/plan-69.md §3 + /tmp/plan-69-v2.md §3).
O detalhe e o portal hoje NÃO iteram `messages`, então as asserções RED
falham antes do partial `includes/mensagens.html` + `mensagens.css` (Dispatch 2).
T10, T13 e T15 são guardas do form v2 (bloco inline intocado) e passam
antes e depois do código.
"""
import json
import os
import tempfile

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, TestCase
from django.urls import reverse

from ieb.models import (
    Atividade,
    AtividadeRegistro,
    Componente,
    Projeto,
)

from .helpers import ATIVIDADES_TEST_DATA, _vincular_usuario_equipe

# Substrings exatas do HTML renderizado pelo partial includes/mensagens.html
# (e pelo bloco inline do form v2, que tem o mesmo markup). O partial
# renderiza cada <div> numa linha só e o autoescape não mexe em acentos.
SUCESSO_SALVO = '<div class="message success">Registro de atividade salvo com sucesso!</div>'
ERRO_PENDENTES = '<div class="message error">Não é possível finalizar. Campos obrigatórios pendentes:'
SUCESSO_FINAL = '<div class="message success">Registro finalizado.</div>'
SUCESSO_REABRIR = '<div class="message success">Registro reaberto como rascunho.</div>'
SUCESSO_EDICAO = '<div class="message success">Registro atualizado.</div>'
SUCESSO_DESCART = '<div class="message success">Registro descartado.</div>'
SUCESSO_RASC = '<div class="message success">Rascunho salvo com sucesso.</div>'
SUCESSO_RASC_ATUALIZ = '<div class="message success">Rascunho atualizado com sucesso.</div>'
PARTIAL = 'includes/mensagens.html'
CSS = 'ieb/css/mensagens.css'
V2_TEMPLATE = 'atividade_registro_form_v2.html'
DESCRICAO_VALIDA = 'Descrição da atividade com pelo menos oitenta caracteres para passar na validação de tamanho mínimo exigida no formulário.'


class MensagensTemplatesTest(TestCase):
    """Comportamento observável das messages nos templates (Issue #69)."""

    @classmethod
    def setUpTestData(cls):
        cls._tmp = tempfile.NamedTemporaryFile('w', delete=False, suffix='.json')
        json.dump(ATIVIDADES_TEST_DATA, cls._tmp)
        cls._tmp.close()
        call_command('setup_dados_dev_danida', json=cls._tmp.name, verbosity=0)

        User = get_user_model()
        cls.autor, _ = User.objects.get_or_create(
            username='autor-msg', defaults={'is_active': True})
        cls.autor.set_password('x')
        cls.autor.save()
        _vincular_usuario_equipe(cls.autor)

    @classmethod
    def tearDownClass(cls):
        try:
            os.unlink(cls._tmp.name)
        except FileNotFoundError:
            pass
        super().tearDownClass()

    def setUp(self):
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

    def _payload_valido(self):
        """Payload completo válido (descrição >= 80 caracteres) — copy de criar.py."""
        return {
            'projeto': str(self.projeto.pk),
            'componente': str(self.comp.pk),
            'atividade': str(self.atv.pk),
            'data_inicio': '2026-01-01',
            'data_final': '2026-01-10',
            'descricao': DESCRICAO_VALIDA,
            'local': 'L',
            'email_organizacao': 'a@b.com',
        }

    # ---- T1–T7: mensagens chegando ao destino certo ----

    def test_finalizar_form_v2_mostra_sucesso_no_detalhe(self):
        """T1 (critério 1): sucesso do form v2 aparece no detalhe."""
        self.client.force_login(self.autor)
        payload = self._payload_valido()
        payload['submit_action'] = 'finalizar'
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost', follow=True,
        )
        self.assertContains(r, SUCESSO_SALVO)
        reg = AtividadeRegistro.objects.get(descricao=DESCRICAO_VALIDA)
        self.assertEqual(
            r.redirect_chain[-1][0],
            reverse('atividade_registro_detalhe', kwargs={'pk': reg.pk}),
        )
        self.assertEqual(reg.status, 'finalizado')

    def test_finalizar_com_pendencias_mostra_erro_no_detalhe(self):
        """T2 (critério 2): erro de pendências aparece no detalhe; segue rascunho."""
        self.client.force_login(self.autor)
        vazio = AtividadeRegistro.objects.create(
            projeto=self.projeto, usuario=self.autor)
        r = self.client.post(
            reverse('atividade_registro_finalizar', kwargs={'pk': vazio.pk}),
            HTTP_HOST='localhost', follow=True,
        )
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, ERRO_PENDENTES)
        self.assertEqual(
            r.redirect_chain[-1][0],
            reverse('atividade_registro_detalhe', kwargs={'pk': vazio.pk}),
        )
        vazio.refresh_from_db()
        self.assertEqual(vazio.status, AtividadeRegistro.STATUS_RASCUNHO)

    def test_finalizar_pelo_detalhe_mostra_sucesso(self):
        """T3 (critério 3): finalizar pelo detalhe mostra 'Registro finalizado.'"""
        self.client.force_login(self.autor)
        r = self.client.post(
            reverse('atividade_registro_finalizar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost', follow=True,
        )
        self.assertContains(r, SUCESSO_FINAL)
        self.rascunho.refresh_from_db()
        self.assertEqual(self.rascunho.status, 'finalizado')

    def test_reabrir_mostra_sucesso_no_detalhe(self):
        """T4 (critério 4): reabrir mostra 'Registro reaberto como rascunho.'"""
        self.client.force_login(self.autor)
        r = self.client.post(
            reverse('atividade_registro_reabrir', kwargs={'pk': self.finalizado.pk}),
            HTTP_HOST='localhost', follow=True,
        )
        self.assertContains(r, SUCESSO_REABRIR)
        self.finalizado.refresh_from_db()
        self.assertEqual(self.finalizado.status, 'rascunho')

    def test_editar_e_finalizar_mostra_sucesso_no_detalhe(self):
        """T5 (critério 5): editar + finalizar mostra 'Registro atualizado.' no detalhe."""
        self.client.force_login(self.autor)
        payload = self._payload_valido()
        payload['submit_action'] = 'finalizar'
        r = self.client.post(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            data=payload, HTTP_HOST='localhost', follow=True,
        )
        self.assertContains(r, SUCESSO_EDICAO)
        self.assertEqual(
            r.redirect_chain[-1][0],
            reverse('atividade_registro_detalhe', kwargs={'pk': self.rascunho.pk}),
        )

    def test_mensagem_nao_reaparece_ao_recarregar_detalhe(self):
        """T6 (critério 7): mensagem vista no detalhe não reaparece no reload."""
        self.client.force_login(self.autor)
        r = self.client.post(
            reverse('atividade_registro_reabrir', kwargs={'pk': self.finalizado.pk}),
            HTTP_HOST='localhost', follow=True,
        )
        self.assertContains(r, SUCESSO_REABRIR)
        r2 = self.client.get(
            reverse('atividade_registro_detalhe', kwargs={'pk': self.finalizado.pk}),
            HTTP_HOST='localhost',
        )
        self.assertNotContains(r2, SUCESSO_REABRIR)

    def test_mensagem_do_detalhe_nao_vaza_para_o_form_v2(self):
        """T7 (critério 8): mensagem consumida no detalhe não vaza para o form v2.

        RED: hoje o detalhe não itera messages, a mensagem fica represada no
        cookie e o form v2 a exibe fora de contexto.
        """
        self.client.force_login(self.autor)
        payload = self._payload_valido()
        payload['submit_action'] = 'finalizar'
        self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost', follow=True,
        )
        r2 = self.client.get(
            reverse('atividade_registro_v2'), HTTP_HOST='localhost',
        )
        self.assertNotContains(r2, 'Registro de atividade salvo com sucesso!')

    # ---- T8–T9: estrutura do detalhe e do portal ----

    def test_detalhe_inclui_partial_de_mensagens_sem_caixa_vazia(self):
        """T8 (critérios 10 e 12): detalhe usa o partial e não tem caixa vazia."""
        self.client.force_login(self.autor)
        r = self.client.get(
            reverse('atividade_registro_detalhe', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 200)
        self.assertTemplateUsed(r, PARTIAL)
        self.assertContains(r, CSS)
        self.assertNotContains(r, 'messages-wrapper')

    def test_descartar_mostra_mensagem_no_portal_uma_unica_vez(self):
        """T9 (critérios 6, 7 e 12): descartar mostra a mensagem no portal, uma vez."""
        self.client.force_login(self.autor)
        r = self.client.post(
            reverse('atividade_registro_descartar', kwargs={'pk': self.rascunho.pk}),
            HTTP_HOST='localhost', follow=True,
        )
        self.assertContains(r, SUCESSO_DESCART)
        self.assertTemplateUsed(r, PARTIAL)
        self.assertContains(r, CSS)
        self.assertEqual(r.redirect_chain[-1][0], reverse('ieb_index'))
        r2 = self.client.get(reverse('ieb_index'), HTTP_HOST='localhost')
        self.assertNotContains(r2, SUCESSO_DESCART)

    # ---- T10, T13, T15: guardas do form v2 (intocado neste PR) ----

    def test_form_v2_criacao_continua_exibindo_rascunho_salvo(self):
        """T10 (guarda, critérios 9 e 12): form v2 continua exibindo 'Rascunho salvo...'"""
        self.client.force_login(self.autor)
        payload = self._payload_valido()
        payload['submit_action'] = 'salvar_rascunho'
        r = self.client.post(
            reverse('atividade_registro_v2'),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 200)
        self.assertTemplateUsed(r, V2_TEMPLATE)
        self.assertContains(r, SUCESSO_RASC)

    def test_edicao_salvar_rascunho_mostra_rascunho_atualizado(self):
        """T13 (guarda, critério 9): edição + salvar_rascunho mostra 'Rascunho atualizado...'"""
        self.client.force_login(self.autor)
        payload = self._payload_valido()
        payload['submit_action'] = 'salvar_rascunho'
        r = self.client.post(
            reverse('atividade_registro_editar', kwargs={'pk': self.rascunho.pk}),
            data=payload, HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 200)
        self.assertTemplateUsed(r, V2_TEMPLATE)
        self.assertContains(r, SUCESSO_RASC_ATUALIZ)
        self.rascunho.refresh_from_db()
        self.assertEqual(self.rascunho.status, AtividadeRegistro.STATUS_RASCUNHO)

    def test_form_v2_sem_mensagens_nao_tem_caixa_vazia(self):
        """T15 (guarda, critério 10): form v2 sem mensagens não tem caixa vazia."""
        self.client.force_login(self.autor)
        r = self.client.get(
            reverse('atividade_registro_v2'), HTTP_HOST='localhost',
        )
        self.assertEqual(r.status_code, 200)
        self.assertNotContains(r, 'messages-wrapper')

    # ---- T14: estrutura do portal sem mensagens ----

    def test_portal_inclui_partial_sem_caixa_vazia(self):
        """T14 (critérios 10 e 12): portal usa o partial e não tem caixa vazia."""
        self.client.force_login(self.autor)
        r = self.client.get(reverse('ieb_index'), HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 200)
        self.assertTemplateUsed(r, PARTIAL)
        self.assertContains(r, CSS)
        self.assertNotContains(r, 'messages-wrapper')
