"""Issue #63.2 — fail-closed do DOMAIN, lote e retorno do send_messages (L1–L8).

DOMAIN ausente/inválido bloqueia TUDO antes de gerar PDF e abrir SMTP;
retorno incompleto do backend levanta NotificacaoIncompleta e libera a
reserva; logs de falha não carregam endereços nem traceback.
"""
import logging
from smtplib import SMTPRecipientsRefused

from django.core.exceptions import ImproperlyConfigured
from django.test import TestCase, override_settings

from ieb.views.helpers_notificacao import (
    enviar_email_notificacao,
    notificar_finalizacao,
)

from .notificacao_fixtures import (
    BackendParcial,
    NotificacaoFixtureMixin,
    _patch_envio,
    _mensagens,
)

ERRO_SMTP_ORG = SMTPRecipientsRefused({
    'org@parceiro.org': (550, b'5.1.1 <org@parceiro.org> unknown'),
})


@override_settings(DOMAIN='terra.exemplo.org', USE_HTTPS=True,
                   MONITORING_EMAIL='')
class NotificacaoEnvioLoteTest(NotificacaoFixtureMixin, TestCase):
    """L1–L8: DOMAIN, envio do lote, retorno do backend e logs sem PII."""

    def _url_acesso(self, dominio='terra.exemplo.org'):
        return f'https://{dominio}/ieb/atividade/{self.rascunho.pk}/acesso/'

    def _notificar_com_erro(self, dominio):
        """notificar_finalizacao com DOMAIN ruim; devolve (res, logs, mocks)."""
        self._finalizar_registro()
        with override_settings(DOMAIN=dominio):
            with _patch_envio() as (mock_pdf, mock_be):
                with self.assertLogs('ieb.views.helpers_notificacao',
                                     level='ERROR') as logs:
                    resultado = notificar_finalizacao(self.rascunho.pk)
        return resultado, mock_pdf, mock_be, logs

    # ─── L1 ───

    def test_domain_vazio_fail_closed(self):
        """L1: DOMAIN='' → exceção, nada enviado, ERROR e reserva liberada."""
        with override_settings(DOMAIN=''):
            with _patch_envio() as (mock_pdf, mock_be):
                with self.assertRaises(ImproperlyConfigured):
                    enviar_email_notificacao(
                        self.rascunho.pk, 'org@parceiro.org')
                mock_pdf.assert_not_called()
                mock_be.assert_not_called()
        resultado, mock_pdf, mock_be, logs = self._notificar_com_erro('')
        self.assertIs(resultado, False)
        mock_pdf.assert_not_called()
        mock_be.assert_not_called()
        self.rascunho.refresh_from_db()
        self.assertIsNone(self.rascunho.notificacao_enviada_em)
        self.assertEqual(len(logs.records), 1)
        self.assertIn(f'pk={self.rascunho.pk}', logs.output[0])
        self.assertIn('ImproperlyConfigured', logs.output[0])

    # ─── L2 ───

    def test_domain_invalido_fail_closed(self):
        """L2: hosts inválidos (co-review + bordas) bloqueiam tudo."""
        invalidos = [
            'a..b', 'a.-b', 'localhost:99999', '-a.com', 'a-.com',
            'https://x', 'x/', 'x y', 'x@y',
            '.exemplo.org', 'exemplo.org.', 'servidor',
            'a' * 64 + '.org', 'localhost:65536', 'localhost:0', 'localhost:',
        ]
        for dominio in invalidos:
            with self.subTest(dominio=dominio):
                self._zerar_reserva()
                with override_settings(DOMAIN=dominio):
                    with _patch_envio() as (mock_pdf, mock_be):
                        with self.assertRaises(ImproperlyConfigured):
                            enviar_email_notificacao(
                                self.rascunho.pk, 'org@parceiro.org')
                        mock_pdf.assert_not_called()
                        mock_be.assert_not_called()
                resultado, mock_pdf, mock_be, logs = \
                    self._notificar_com_erro(dominio)
                self.assertIs(resultado, False)
                mock_pdf.assert_not_called()
                mock_be.assert_not_called()
                self.rascunho.refresh_from_db()
                self.assertIsNone(self.rascunho.notificacao_enviada_em)
                self.assertEqual(len(logs.records), 1)
                self.assertIn(f'pk={self.rascunho.pk}', logs.output[0])
                self.assertIn('ImproperlyConfigured', logs.output[0])

    # ─── L3 ───

    def test_esquema_http_https(self):
        """L3: o link do aviso usa https/http conforme USE_HTTPS."""
        for use_https, esquema in ((True, 'https'), (False, 'http')):
            with self.subTest(use_https=use_https):
                self._zerar_reserva()
                with override_settings(
                        DOMAIN='localhost', USE_HTTPS=use_https):
                    self._finalizar_registro()
                    with _patch_envio() as (mock_pdf, mock_be):
                        notificar_finalizacao(self.rascunho.pk)
                msg_org = [m for m in _mensagens(mock_be)
                           if 'org@parceiro.org' in m.to][0]
                self.assertIn(
                    f'{esquema}://localhost/ieb/atividade/'
                    f'{self.rascunho.pk}/acesso/', msg_org.body)

    # ─── L4 ───

    def test_retorno_incompleto_libera_reserva(self):
        """L4: send_messages devolvendo 0 ou menos que o lote → falha."""
        for retorno in (0, 2):
            with self.subTest(retorno=retorno):
                self._zerar_reserva()
                with override_settings(MONITORING_EMAIL='monitor@ieb.org'):
                    self._finalizar_registro()
                    with _patch_envio() as (mock_pdf, mock_be):
                        backend = mock_be.return_value
                        backend.send_messages.side_effect = None
                        backend.send_messages.return_value = retorno
                        with self.assertLogs('ieb.views.helpers_notificacao',
                                             level='ERROR') as logs:
                            resultado = notificar_finalizacao(
                                self.rascunho.pk)
                self.assertIs(resultado, False)
                self.rascunho.refresh_from_db()
                self.assertIsNone(self.rascunho.notificacao_enviada_em)
                self.assertEqual(len(logs.records), 1)
                self.assertIn('NotificacaoIncompleta', logs.output[0])

    # ─── L5 ───

    def test_falha_apos_autor_e_retry_reenvia_lote(self):
        """L5: falha após o autor → reserva liberada; retry reenvia 3."""
        parc = BackendParcial(entregar=1, erro=ERRO_SMTP_ORG)
        self.client.force_login(self.autor)
        with _patch_envio(backend=parc):
            with self.assertLogs('ieb', level='DEBUG'):
                with self.captureOnCommitCallbacks(execute=True):
                    self.client.post(
                        f'/ieb/atividade/{self.rascunho.pk}/finalizar/',
                        HTTP_HOST='localhost')
        self.assertEqual([m.to for m in parc.entregues],
                         [['autor-notif@ieb.org']])
        self.rascunho.refresh_from_db()
        self.assertIsNone(self.rascunho.notificacao_enviada_em)
        with override_settings(MONITORING_EMAIL='monitor@ieb.org'):
            self.client.post(
                f'/ieb/atividade/{self.rascunho.pk}/reabrir/',
                HTTP_HOST='localhost')
            with _patch_envio() as (mock_pdf, mock_be):
                with self.captureOnCommitCallbacks(execute=True):
                    self.client.post(
                        f'/ieb/atividade/{self.rascunho.pk}/finalizar/',
                        HTTP_HOST='localhost')
                self.assertEqual(len(_mensagens(mock_be)), 3)
            self.rascunho.refresh_from_db()
            self.assertIsNotNone(self.rascunho.notificacao_enviada_em)
            self.client.post(
                f'/ieb/atividade/{self.rascunho.pk}/reabrir/',
                HTTP_HOST='localhost')
            with _patch_envio() as (mock_pdf, mock_be):
                with self.captureOnCommitCallbacks(execute=True):
                    self.client.post(
                        f'/ieb/atividade/{self.rascunho.pk}/finalizar/',
                        HTTP_HOST='localhost')
            mock_be.return_value.send_messages.assert_not_called()

    # ─── L6 ───

    def test_falha_apos_primeiro_aviso(self):
        """L6: falha após o 1º aviso → autor e org entregues; retry reenvia."""
        parc = BackendParcial(entregar=2, erro=ERRO_SMTP_ORG)
        with override_settings(MONITORING_EMAIL='monitor@ieb.org'):
            self._finalizar_registro()
            with _patch_envio(backend=parc):
                notificar_finalizacao(self.rascunho.pk)
        self.assertEqual([m.to for m in parc.entregues],
                         [['autor-notif@ieb.org'], ['org@parceiro.org']])
        self.rascunho.refresh_from_db()
        self.assertIsNone(self.rascunho.notificacao_enviada_em)
        self._zerar_reserva()
        with override_settings(MONITORING_EMAIL='monitor@ieb.org'):
            with _patch_envio() as (mock_pdf, mock_be):
                notificar_finalizacao(self.rascunho.pk)
            self.assertEqual(len(_mensagens(mock_be)), 3)

    # ─── L7 ───

    def test_logs_de_falha_sem_enderecos(self):
        """L7: log de falha de envio sem '@', sem exc_info e sem mensagem."""
        parc = BackendParcial(entregar=1, erro=ERRO_SMTP_ORG)
        with override_settings(MONITORING_EMAIL='monitor@ieb.org'):
            self._finalizar_registro()
            with _patch_envio(backend=parc):
                with self.assertLogs('ieb', level='DEBUG') as logs:
                    notificar_finalizacao(self.rascunho.pk)
        formatador = logging.Formatter()
        falhas_envio = [rec for rec in logs.records
                        if rec.levelno >= logging.ERROR]
        self.assertTrue(falhas_envio)
        for rec in logs.records:
            texto = formatador.format(rec)
            self.assertNotIn('@', texto)
            if rec in falhas_envio:
                self.assertIn(f'pk={self.rascunho.pk}', texto)
                self.assertIn('SMTPRecipientsRefused', texto)
                self.assertIsNone(rec.exc_info)

    # ─── L8 ───

    def test_domain_valido_aceito(self):
        """L8: hosts válidos, inclusive localhost e porta, geram o link."""
        validos = ['terra.exemplo.org', 'sub-1.exemplo.org', 'localhost',
                   'LOCALHOST', 'localhost:8000', 'localhost:65535']
        for dominio in validos:
            with self.subTest(dominio=dominio):
                self._zerar_reserva()
                with override_settings(DOMAIN=dominio):
                    self._finalizar_registro()
                    with _patch_envio() as (mock_pdf, mock_be):
                        notificar_finalizacao(self.rascunho.pk)
                msg_org = [m for m in _mensagens(mock_be)
                           if 'org@parceiro.org' in m.to][0]
                self.assertIn(
                    f'https://{dominio}/ieb/atividade/'
                    f'{self.rascunho.pk}/acesso/', msg_org.body)
