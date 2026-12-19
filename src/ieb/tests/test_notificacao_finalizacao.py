"""Issue #68 — caminhos de finalização (rota, form v2, edição) e notificação.

T1–T4, T6, T8, T9, T11, T12 do plano. A regra GREEN fica em
AtividadeRegistro.finalizar() + notificar_finalizacao(); na fase RED
cada teste falha pelo próprio comportamento/ausência, sem ImportError
de módulo (nada de símbolo novo é importado no topo).
"""
from unittest.mock import patch

from smtplib import SMTPException

from django.db import transaction
from django.test import TestCase
from django.urls import reverse

from ieb.models import AtividadeRegistro

from .notificacao_fixtures import NotificacaoFixtureMixin


class NotificacaoFinalizacaoCaminhosTest(NotificacaoFixtureMixin, TestCase):
    """Quem notifica: rota dedicada, form v2 e edição — e quem não notifica."""

    def _url_finalizar(self):
        return reverse('atividade_registro_finalizar',
                       kwargs={'pk': self.rascunho.pk})

    def _url_reabrir(self):
        return reverse('atividade_registro_reabrir',
                       kwargs={'pk': self.rascunho.pk})

    # ─── T1: rota dedicada notifica depois do commit ───

    def test_rota_finalizar_dispara_notificacao_apos_commit(self):
        """T1: POST finalizar/ agenda o callback e envia após o commit."""
        self.client.force_login(self.autor)
        with self._mock_envio() as envio:
            with self.captureOnCommitCallbacks(execute=True) as cbs:
                r = self.client.post(self._url_finalizar(), HTTP_HOST='localhost')
                # Dentro da captura nada executou: a lista só é preenchida
                # na saída do context manager (C8).
                self.assertEqual(envio.call_count, 0)
                self.assertEqual(len(cbs), 0)
            self.assertEqual(len(cbs), 1)
            envio.assert_called_once_with(
                self.rascunho.pk, 'org@parceiro.org')
            self.assertEqual(r.status_code, 302)
            self.rascunho.refresh_from_db()
            self.assertIsNotNone(self.rascunho.notificacao_enviada_em)

    # ─── T2: form v2 notifica exatamente uma vez ───

    def test_form_finalizar_dispara_exatamente_uma_vez(self):
        """T2: POST v2 com finalizar notifica 1 vez (nem 0, nem 2) e marca."""
        self.client.force_login(self.autor)
        with self._mock_envio() as envio:
            with self.captureOnCommitCallbacks(execute=True):
                r = self.client.post(
                    reverse('atividade_registro_v2'),
                    data=self.PAYLOAD_FINALIZAR_V2, HTTP_HOST='localhost',
                )
            self.assertEqual(r.status_code, 302)
            novo = AtividadeRegistro.objects.latest('pk')
            envio.assert_called_once_with(novo.pk, 'org@parceiro.org')
            self.assertIsNotNone(novo.notificacao_enviada_em)

    # ─── T3: edição com finalizar notifica ───

    def test_edicao_finalizar_dispara_notificacao(self):
        """T3: POST editar/ com submit_action='finalizar' notifica 1 vez."""
        self.client.force_login(self.autor)
        payload = dict(self.PAYLOAD_FINALIZAR_V2)
        payload['descricao'] = (
            'rasc-finalizado com descricao longa suficiente para passar '
            'validacao de oitenta caracteres no formulario.'
        )
        with self._mock_envio() as envio:
            with self.captureOnCommitCallbacks(execute=True):
                r = self.client.post(
                    reverse('atividade_registro_editar',
                            kwargs={'pk': self.rascunho.pk}),
                    data=payload, HTTP_HOST='localhost',
                )
            self.assertEqual(r.status_code, 302)
            envio.assert_called_once_with(
                self.rascunho.pk, 'org@parceiro.org')

    # ─── T4: reabrir e finalizar de novo não duplica ───

    def test_reabrir_e_finalizar_de_novo_nao_duplica(self):
        """T4: finalizar → reabrir → finalizar gera 1 envio no total."""
        self.client.force_login(self.autor)
        with self._mock_envio() as envio:
            with self.captureOnCommitCallbacks(execute=True):
                self.client.post(self._url_finalizar(), HTTP_HOST='localhost')
            self.rascunho.refresh_from_db()
            self.assertIsNotNone(self.rascunho.notificacao_enviada_em)
            marcador = self.rascunho.notificacao_enviada_em
            r = self.client.post(self._url_reabrir(), HTTP_HOST='localhost')
            self.assertEqual(r.status_code, 302)
            self.rascunho.refresh_from_db()
            self.assertEqual(
                self.rascunho.status, AtividadeRegistro.STATUS_RASCUNHO)
            self.assertEqual(
                self.rascunho.notificacao_enviada_em, marcador)
            with self.captureOnCommitCallbacks(execute=True):
                self.client.post(self._url_finalizar(), HTTP_HOST='localhost')
            self.assertEqual(envio.call_count, 1)

    # ─── T6: falha de envio pelo form não derruba e loga ───

    def test_falha_envio_no_form_nao_derruba_e_registra_log(self):
        """T6 (8a): falha SMTP no form → 302, finalizado, 1 ERROR com pk."""
        self.client.force_login(self.autor)
        with self._mock_envio(side_effect=SMTPException('smtp fora')):
            with self.assertLogs('ieb.views.helpers_notificacao',
                                 level='ERROR') as logs:
                with self.captureOnCommitCallbacks(execute=True):
                    r = self.client.post(
                        reverse('atividade_registro_v2'),
                        data=self.PAYLOAD_FINALIZAR_V2,
                        HTTP_HOST='localhost',
                    )
            self.assertEqual(len(logs.records), 1)
        self.assertEqual(r.status_code, 302)
        novo = AtividadeRegistro.objects.latest('pk')
        self.assertEqual(novo.status, AtividadeRegistro.STATUS_FINALIZADO)

    # ─── T8 (D4): save sem submit_action não notifica ───

    def test_save_sem_submit_action_nao_notifica(self):
        """T8 (D4): save válido sem finalizar fica em rascunho sem e-mail."""
        self.client.force_login(self.autor)
        payload = dict(self.PAYLOAD_FINALIZAR_V2)
        payload.pop('submit_action')
        with self._mock_envio() as envio:
            with self.captureOnCommitCallbacks(execute=True):
                r = self.client.post(
                    reverse('atividade_registro'),
                    data=payload, HTTP_HOST='localhost',
                )
            self.assertEqual(r.status_code, 302)
            novo = AtividadeRegistro.objects.latest('pk')
            self.assertEqual(novo.status, AtividadeRegistro.STATUS_RASCUNHO)
            envio.assert_not_called()

    # ─── T9 (guarda): finalização revertida por rollback não notifica ───

    def test_finalizacao_revertida_nao_notifica(self):
        """T9: set_rollback(True) descarta o callback agendado."""
        with self._mock_envio() as envio:
            with self.captureOnCommitCallbacks(execute=True) as cbs:
                with transaction.atomic():
                    self.rascunho.finalizar()
                    transaction.set_rollback(True)
            self.assertEqual(len(cbs), 0)
            envio.assert_not_called()
        self.rascunho.refresh_from_db()
        self.assertEqual(
            self.rascunho.status, AtividadeRegistro.STATUS_RASCUNHO)

    # ─── T11 (guarda): erro de pessoas faz rollback e não notifica ───

    def test_finalizar_com_erro_de_pessoas_faz_rollback_e_nao_notifica(self):
        """T11: erro de indicadores (set_rollback) → nada persistido, 0 envio."""
        self.client.force_login(self.autor)
        antes = AtividadeRegistro.all_objects.count()
        with patch('ieb.views.atividade_indicadores._processar_indicadores',
                   return_value=[{'id': 'x1', 'erro': 'CPF inválido'}]):
            with self._mock_envio() as envio:
                with self.captureOnCommitCallbacks(execute=True) as cbs:
                    r = self.client.post(
                        reverse('atividade_registro_v2'),
                        data=self.PAYLOAD_FINALIZAR_V2,
                        HTTP_HOST='localhost',
                    )
        self.assertEqual(r.status_code, 200)
        self.assertEqual(AtividadeRegistro.all_objects.count(), antes)
        self.assertEqual(len(cbs), 0)
        envio.assert_not_called()

    # ─── T12: edição com salvar_rascunho não notifica ───

    def test_edicao_salvar_rascunho_nao_notifica(self):
        """T12: POST editar/ com salvar_rascunho não notifica nem marca."""
        self.client.force_login(self.autor)
        payload = dict(self.PAYLOAD_FINALIZAR_V2)
        payload['submit_action'] = 'salvar_rascunho'
        with self._mock_envio() as envio:
            with self.captureOnCommitCallbacks(execute=True):
                r = self.client.post(
                    reverse('atividade_registro_editar',
                            kwargs={'pk': self.rascunho.pk}),
                    data=payload, HTTP_HOST='localhost',
                )
            self.assertEqual(r.status_code, 200)
            self.rascunho.refresh_from_db()
            self.assertEqual(
                self.rascunho.status, AtividadeRegistro.STATUS_RASCUNHO)
            envio.assert_not_called()
            self.assertIsNone(self.rascunho.notificacao_enviada_em)

    # ─── T13 (Greptile P1): rebuild de rascunho inválido preserva marcador ───

    def test_reabrir_salvar_rascunho_invalido_preserva_marcador(self):
        """T13: reabrir + salvar_rascunho inválido + finalizar = 1 e-mail.

        Greptile P1: ValueError em form.save(commit=False) reconstrói a
        instance com notificacao_enviada_em=None; o save() gravava todos os
        campos e apagava o marcador — o finalizar seguinte reenviava.
        """
        self.client.force_login(self.autor)
        with self._mock_envio() as envio:
            # 1) finalizar → notifica e marca
            with self.captureOnCommitCallbacks(execute=True):
                self.client.post(self._url_finalizar(), HTTP_HOST='localhost')
            self.assertEqual(envio.call_count, 1)
            self.rascunho.refresh_from_db()
            self.assertIsNotNone(self.rascunho.notificacao_enviada_em)
            # 2) reabrir → volta a rascunho, marcador intacto
            r = self.client.post(self._url_reabrir(), HTTP_HOST='localhost')
            self.assertEqual(r.status_code, 302)
            self.rascunho.refresh_from_db()
            self.assertEqual(
                self.rascunho.status, AtividadeRegistro.STATUS_RASCUNHO)
            # 3) salvar_rascunho com e-mail inválido (ValueError → rebuild)
            payload = dict(self.PAYLOAD_FINALIZAR_V2)
            payload['submit_action'] = 'salvar_rascunho'
            payload['email_organizacao'] = 'nao-e-email'
            r = self.client.post(
                reverse('atividade_registro_editar',
                        kwargs={'pk': self.rascunho.pk}),
                data=payload, HTTP_HOST='localhost',
            )
            self.assertEqual(r.status_code, 200)
            self.rascunho.refresh_from_db()
            self.assertIsNotNone(
                self.rascunho.notificacao_enviada_em)
            # 4) finalizar de novo → ainda 1 envio no total
            with self.captureOnCommitCallbacks(execute=True):
                self.client.post(self._url_finalizar(), HTTP_HOST='localhost')
            self.assertEqual(envio.call_count, 1)
