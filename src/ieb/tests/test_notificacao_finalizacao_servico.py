"""Issue #68 — serviço de notificação, contrato de falhas e envio real.

T5, T7, T10, T13–T19 do plano (§D e §C da v2). Os símbolos novos
(`notificar_finalizacao`, `_liberar_reserva`) são importados dentro de
cada teste para que a fase RED produza falha por teste (RED-a por
ausência), e não ImportError do módulo inteiro.
"""
import logging
import re
import unicodedata
from datetime import timedelta
from unittest.mock import patch

from smtplib import SMTPException

from django.db import DatabaseError
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from ieb.models import AtividadeRegistro

from .notificacao_fixtures import (
    NotificacaoFixtureMixin,
    _mensagens,
    _patch_envio,
)


def _slug_esperado(text):
    """Replica o _slug de helpers_notificacao para montar o nome esperado."""
    text = unicodedata.normalize('NFKD', str(text)).encode(
        'ascii', 'ignore').decode('ascii')
    text = re.sub(r'[^\w]', '_', text)
    return re.sub(r'_+', '_', text).strip('_')


@override_settings(DOMAIN='terra.exemplo.org', USE_HTTPS=True,
                   MONITORING_EMAIL='')
class NotificacaoFinalizacaoServicoTest(NotificacaoFixtureMixin, TestCase):
    """Contrato de notificar_finalizacao: reserva, falhas e envio real."""

    def _url_finalizar(self):
        return reverse('atividade_registro_finalizar',
                       kwargs={'pk': self.rascunho.pk})

    def _url_reabrir(self):
        return reverse('atividade_registro_reabrir',
                       kwargs={'pk': self.rascunho.pk})

    # ─── T5: falha de envio na rota não derruba e loga ERROR ───

    def test_falha_envio_na_rota_nao_derruba_e_registra_log(self):
        """T5 (8a, D9): falha SMTP → 302, finalizado, 1 ERROR com pk e
        classe, sem traceback e sem a mensagem da exceção."""
        self.client.force_login(self.autor)
        with self._mock_envio(side_effect=SMTPException('smtp fora')):
            with self.assertLogs('ieb.views.helpers_notificacao',
                                 level='ERROR') as logs:
                with self.captureOnCommitCallbacks(execute=True):
                    r = self.client.post(
                        self._url_finalizar(), HTTP_HOST='localhost')
            self.assertEqual(len(logs.records), 1)
            self.assertIn(f'pk={self.rascunho.pk}', logs.output[0])
            self.assertIsNone(logs.records[0].exc_info)
            self.assertIn('SMTPException', logs.output[0])
        self.assertEqual(r.status_code, 302)
        self.rascunho.refresh_from_db()
        self.assertEqual(
            self.rascunho.status, AtividadeRegistro.STATUS_FINALIZADO)
        self.assertIsNone(self.rascunho.notificacao_enviada_em)

    # ─── T7: após falha, nova finalização tenta de novo ───

    def test_apos_falha_nova_finalizacao_tenta_de_novo(self):
        """T7: falha libera o marcador; refinalizar envia (2 chamadas)."""
        self.client.force_login(self.autor)
        with self._mock_envio(side_effect=[SMTPException('x'), None]) as envio:
            with self.assertLogs('ieb.views.helpers_notificacao',
                                 level='ERROR'):
                with self.captureOnCommitCallbacks(execute=True):
                    self.client.post(
                        self._url_finalizar(), HTTP_HOST='localhost')
            self.client.post(self._url_reabrir(), HTTP_HOST='localhost')
            with self.captureOnCommitCallbacks(execute=True):
                self.client.post(
                    self._url_finalizar(), HTTP_HOST='localhost')
            self.assertEqual(envio.call_count, 2)
            self.rascunho.refresh_from_db()
            self.assertIsNotNone(self.rascunho.notificacao_enviada_em)

    # ─── T10: PDF nulo levanta RuntimeError sem abrir SMTP ───

    def test_pdf_nulo_levanta_runtimeerror_sem_abrir_smtp(self):
        """T10: gerar_pdf → None levanta RuntimeError; EmailBackend intocado."""
        from ieb.views.helpers_notificacao import enviar_email_notificacao
        with patch('ieb.views.helpers_notificacao.gerar_pdf',
                   return_value=None) as mock_pdf:
            with patch('ieb.views.helpers_notificacao.EmailBackend') as mock_be:
                with self.assertRaises(RuntimeError):
                    enviar_email_notificacao(
                        self.rascunho.pk, 'org@parceiro.org')
                mock_be.assert_not_called()
        mock_pdf.assert_called_once()

    # ─── T13 (8c): pk inexistente → False + WARNING sem traceback ───

    def test_pk_inexistente_retorna_false_e_loga_warning(self):
        """T13: notificar_finalizacao(pk inexistente) → False, 1 WARNING."""
        from ieb.views.helpers_notificacao import notificar_finalizacao
        with self._mock_envio() as envio:
            with self.assertLogs('ieb.views.helpers_notificacao',
                                 level='WARNING') as logs:
                resultado = notificar_finalizacao(999999)
            self.assertIs(resultado, False)
            self.assertEqual(len(logs.records), 1)
            self.assertEqual(logs.records[0].levelno, logging.WARNING)
            self.assertIn('pk=999999', logs.output[0])
            self.assertIsNone(logs.records[0].exc_info)
            envio.assert_not_called()

    # ─── T14 (8b): falha no envio E na liberação não propaga ───

    def test_falha_ao_liberar_reserva_nao_propaga(self):
        """T14 (8b): dupla falha → 2 ERROR, marcador fica preenchido."""
        from ieb.views.helpers_notificacao import notificar_finalizacao
        AtividadeRegistro.objects.filter(pk=self.rascunho.pk).update(
            status=AtividadeRegistro.STATUS_FINALIZADO)
        with self._mock_envio(side_effect=SMTPException('smtp fora')):
            with patch('ieb.views.helpers_notificacao._liberar_reserva',
                       side_effect=DatabaseError('db fora')):
                with self.assertLogs('ieb.views.helpers_notificacao',
                                     level='ERROR') as logs:
                    resultado = notificar_finalizacao(self.rascunho.pk)
            self.assertIs(resultado, False)
            self.assertEqual(len(logs.records), 2)
            self.assertIn(f'pk={self.rascunho.pk}', logs.output[0])
            self.assertIn(f'pk={self.rascunho.pk}', logs.output[1])
            self.assertIsNone(logs.records[0].exc_info)
            self.assertIn('SMTPException', logs.output[0])
            self.assertIsNotNone(logs.records[1].exc_info)
        self.rascunho.refresh_from_db()
        self.assertIsNotNone(self.rascunho.notificacao_enviada_em)

    # ─── T15: reserva em andamento impede segundo envio ───

    def test_reserva_em_andamento_impede_segundo_envio(self):
        """T15: marcador já reservado (outro worker) → False, sem envio."""
        from ieb.views.helpers_notificacao import notificar_finalizacao
        em_andamento = timezone.now()
        AtividadeRegistro.all_objects.filter(pk=self.rascunho.pk).update(
            status=AtividadeRegistro.STATUS_FINALIZADO,
            notificacao_enviada_em=em_andamento,
        )
        with self._mock_envio() as envio:
            resultado = notificar_finalizacao(self.rascunho.pk)
            self.assertIs(resultado, False)
            envio.assert_not_called()
            self.rascunho.refresh_from_db()
            self.assertEqual(
                self.rascunho.notificacao_enviada_em, em_andamento)

    # ─── T16: liberação não apaga a reserva de outra execução ───

    def test_liberacao_nao_apaga_reserva_de_outra_execucao(self):
        """T16: falha após reserva trocada → marcador é o outro timestamp."""
        from ieb.views.helpers_notificacao import notificar_finalizacao
        reserva_outra = timezone.now() + timedelta(hours=1)
        AtividadeRegistro.objects.filter(pk=self.rascunho.pk).update(
            status=AtividadeRegistro.STATUS_FINALIZADO)

        def _envia_e_troca_reserva(*args, **kwargs):
            AtividadeRegistro.all_objects.filter(
                pk=self.rascunho.pk).update(
                notificacao_enviada_em=reserva_outra)
            raise SMTPException('smtp fora')

        with self._mock_envio(side_effect=_envia_e_troca_reserva):
            with self.assertLogs('ieb.views.helpers_notificacao',
                                 level='ERROR'):
                resultado = notificar_finalizacao(self.rascunho.pk)
            self.assertIs(resultado, False)
        self.rascunho.refresh_from_db()
        self.assertEqual(
            self.rascunho.notificacao_enviada_em, reserva_outra)

    # ─── T17 (§C): envio real pela rota sem equipe_projeto ───

    def test_envio_real_pela_rota_sem_equipe_projeto(self):
        """T17: equipe_projeto=NULL → 2 mensagens; anexo sem 'None' no autor
        e aviso sem anexo para o endereço digitado."""
        AtividadeRegistro.objects.filter(pk=self.rascunho.pk).update(
            equipe_projeto=None)
        self.client.force_login(self.autor)
        with _patch_envio() as (mock_pdf, mock_be):
            with self.captureOnCommitCallbacks(execute=True):
                r = self.client.post(
                    self._url_finalizar(), HTTP_HOST='localhost')
            self.assertEqual(
                mock_be.return_value.send_messages.call_count, 1)
        mensagens = _mensagens(mock_be)
        self.assertEqual(len(mensagens), 2)
        mensagem = mensagens[0]
        self.assertEqual(mensagem.to, ['autor-notif@ieb.org'])
        nome_arquivo = mensagem.attachments[0][0]
        self.assertNotIn('None', nome_arquivo)
        self.assertTrue(nome_arquivo.endswith('_20260101.pdf'))
        aviso = mensagens[1]
        self.assertEqual(aviso.to, ['org@parceiro.org'])
        self.assertEqual(aviso.attachments, [])
        self.assertEqual(r.status_code, 302)
        self.rascunho.refresh_from_db()
        self.assertIsNotNone(self.rascunho.notificacao_enviada_em)

    # ─── T18 (§C): envio direto sem equipe_projeto não quebra ───

    def test_enviar_email_sem_equipe_projeto_nao_quebra(self):
        """T18: enviar_email_notificacao com equipe NULL → send_messages 1x."""
        from ieb.views.helpers_notificacao import enviar_email_notificacao
        AtividadeRegistro.objects.filter(pk=self.rascunho.pk).update(
            equipe_projeto=None)
        with _patch_envio() as (mock_pdf, mock_be):
            enviar_email_notificacao(
                self.rascunho.pk, 'org@parceiro.org')
            self.assertEqual(
                mock_be.return_value.send_messages.call_count, 1)

    # ─── T19 (guarda): com equipe, nome do PDF mantém o segmento ───

    def test_enviar_email_com_equipe_mantem_nome_do_pdf(self):
        """T19: anexo termina em _<slug da equipe>.pdf (formato inalterado)."""
        from ieb.views.helpers_notificacao import enviar_email_notificacao
        slug_equipe = _slug_esperado(
            self.rascunho.equipe_projeto.equipe.nome)
        with _patch_envio() as (mock_pdf, mock_be):
            enviar_email_notificacao(
                self.rascunho.pk, 'org@parceiro.org')
        mensagem = mock_be.return_value.send_messages.call_args[0][0][0]
        nome_arquivo = mensagem.attachments[0][0]
        self.assertTrue(
            nome_arquivo.endswith(f'_{slug_equipe}.pdf'), nome_arquivo)
