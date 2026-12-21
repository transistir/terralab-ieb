"""Issue #63.2 — destinatários por perfil (P1–P17 do plano v3 §5-A).

Autor com e-mail válido na conta recebe o PDF completo; `email_organizacao`
e `MONITORING_EMAIL` recebem só o aviso institucional (sem anexo, texto
fixo, com link). Deduplicação por chave sem caixa nem espaços.
"""
import logging

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from ieb.models import AtividadeRegistro

from ieb.views.helpers_notificacao import notificar_finalizacao

from .helpers import _vincular_usuario_equipe
from .notificacao_fixtures import (
    DESCRICAO_FINALIZAVEL,
    NotificacaoFixtureMixin,
    MidiaTempMixin,
    _mensagens,
    _patch_backend,
    _patch_envio,
    aviso_esperado,
    criar_lista,
)


@override_settings(DOMAIN='terra.exemplo.org', USE_HTTPS=True,
                   MONITORING_EMAIL='')
class NotificacaoPorPerfilTest(MidiaTempMixin, NotificacaoFixtureMixin,
                               TestCase):
    """P1–P15: quem recebe o PDF completo e quem recebe o aviso."""

    def _url_acesso(self):
        return ('https://terra.exemplo.org/ieb/atividade/'
                f'{self.rascunho.pk}/acesso/')

    def _notificar(self):
        self._finalizar_registro()
        with _patch_envio() as (mock_pdf, mock_be):
            resultado = notificar_finalizacao(self.rascunho.pk)
        return resultado, mock_pdf, mock_be

    # ─── P1 ───

    def test_autor_recebe_pdf_completo_com_aviso(self):
        """P1: msgs[0] vai para o autor, com 1 anexo PDF e aviso no corpo."""
        _, _, mock_be = self._notificar()
        msgs = _mensagens(mock_be)
        self.assertEqual(msgs[0].to, ['autor-notif@ieb.org'])
        self.assertEqual(len(msgs[0].attachments), 1)
        self.assertEqual(msgs[0].attachments[0][2], 'application/pdf')
        self.assertIn('Não repasse', msgs[0].body)
        self.assertEqual(
            msgs[0].subject,
            'TerraLab: relatório do seu registro de atividade (confidencial)')

    # ─── P2 ───

    def test_digitado_recebe_aviso_exato_sem_anexo(self):
        """P2: mensagem do endereço digitado = aviso institucional exato."""
        _, _, mock_be = self._notificar()
        msg_org = [m for m in _mensagens(mock_be)
                   if m.to == ['org@parceiro.org']][0]
        self.assertEqual(msg_org.attachments, [])
        self.assertEqual(
            msg_org.body,
            aviso_esperado(self.rascunho.pk, self._url_acesso()))
        self.assertEqual(
            msg_org.subject,
            f'TerraLab: registro de atividade nº {self.rascunho.pk} finalizado')

    # ─── P3 ───

    def test_monitoring_recebe_mesmo_aviso_separado(self):
        """P3: monitor recebe o mesmo aviso, em mensagem separada."""
        with override_settings(MONITORING_EMAIL='monitor@ieb.org'):
            _, _, mock_be = self._notificar()
        msgs = _mensagens(mock_be)
        self.assertEqual(len(msgs), 3)
        monitor = [m for m in msgs if m.to == ['monitor@ieb.org']]
        self.assertEqual(len(monitor), 1)
        self.assertEqual(monitor[0].attachments, [])
        self.assertEqual(
            monitor[0].body,
            aviso_esperado(self.rascunho.pk, self._url_acesso()))

    # ─── P4 ───

    def test_avisos_sem_pii(self):
        """P4: aviso (org e monitor) não leva projeto, atividade, pessoas.

        Usa o EmailBackend falso com `gerar_pdf` real: havendo lista, o
        passo B da D5 mescla páginas reais — o mock do `gerar_pdf` (dos
        demais P) não sustenta o pipeline do anexo.
        """
        with override_settings(MONITORING_EMAIL='monitor@ieb.org'):
            AtividadeRegistro.objects.filter(pk=self.rascunho.pk).update(
                local='Aldeia Marcador')
            criar_lista(self.rascunho, 'presenca_Fulano.pdf', b'%PDF-1.4 x')
            self._finalizar_registro()
            with _patch_backend() as mock_be:
                notificar_finalizacao(self.rascunho.pk)
        equipe_nome = self.rascunho.equipe_projeto.equipe.nome
        proibidos = [
            self.projeto.nome, self.projeto.nome_fant, self.atv.nome,
            'autor-notif', equipe_nome, DESCRICAO_FINALIZAVEL,
            'Aldeia Marcador', 'Fulano', 'autor-notif@ieb.org',
        ]
        for destino in ('org@parceiro.org', 'monitor@ieb.org'):
            with self.subTest(destino=destino):
                msg = [m for m in _mensagens(mock_be) if destino in m.to][0]
                for proibido in proibidos:
                    self.assertNotIn(proibido, msg.body)
                    self.assertNotIn(proibido, msg.subject)
                self.assertEqual(
                    msg.subject,
                    'TerraLab: registro de atividade nº '
                    f'{self.rascunho.pk} finalizado')
                self.assertEqual(msg.attachments, [])

    # ─── P5 ───

    def test_digitado_igual_autor(self):
        """P5: digitado = autor (caixa/espaços à parte) → só o completo."""
        AtividadeRegistro.objects.filter(pk=self.rascunho.pk).update(
            email_organizacao=' Autor-Notif@IEB.org ')
        _, _, mock_be = self._notificar()
        msgs = _mensagens(mock_be)
        self.assertEqual(len(msgs), 1)
        self.assertEqual(msgs[0].to, ['autor-notif@ieb.org'])
        self.assertTrue(msgs[0].attachments)

    # ─── P6 ───

    def test_digitado_igual_monitoring_caixa(self):
        """P6: digitado = monitor com caixa diferente → 1 único aviso."""
        AtividadeRegistro.objects.filter(pk=self.rascunho.pk).update(
            email_organizacao='ORG@parceiro.org')
        with override_settings(MONITORING_EMAIL='org@parceiro.org'):
            _, _, mock_be = self._notificar()
        msgs = _mensagens(mock_be)
        self.assertEqual(len(msgs), 2)
        self.assertEqual(msgs[0].to, ['autor-notif@ieb.org'])
        self.assertTrue(msgs[0].attachments)
        avisos = [m for m in msgs[1:]]
        self.assertEqual(len(avisos), 1)
        # D2: dedup pela chave, mas o destino mantém a grafia do 1º (digitado)
        self.assertEqual(avisos[0].to, ['ORG@parceiro.org'])
        self.assertEqual(avisos[0].attachments, [])

    # ─── P7 ───

    def test_monitoring_igual_autor(self):
        """P7: monitor = autor → nenhum aviso para o autor (2 mensagens)."""
        with override_settings(MONITORING_EMAIL='AUTOR-notif@ieb.org'):
            _, _, mock_be = self._notificar()
        msgs = _mensagens(mock_be)
        self.assertEqual(len(msgs), 2)
        for msg in msgs:
            self.assertNotIn('AUTOR-notif@ieb.org', msg.to)
        self.assertEqual(msgs[0].to, ['autor-notif@ieb.org'])
        self.assertTrue(msgs[0].attachments)

    # ─── P8 ───

    def test_todos_iguais_caixa_espaco(self):
        """P8: autor/digitado/monitor iguais → 1 mensagem para o autor."""
        get_user_model().objects.filter(pk=self.autor.pk).update(
            email=' Autor-Notif@IEB.org ')
        AtividadeRegistro.objects.filter(pk=self.rascunho.pk).update(
            email_organizacao='autor-notif@ieb.org')
        with override_settings(MONITORING_EMAIL='AUTOR-NOTIF@ieb.org '):
            _, _, mock_be = self._notificar()
        msgs = _mensagens(mock_be)
        self.assertEqual(len(msgs), 1)
        self.assertEqual(msgs[0].to, ['Autor-Notif@IEB.org'])
        self.assertTrue(msgs[0].attachments)

    # ─── P9 ───

    def test_email_do_autor_normalizado(self):
        """P9: e-mail do autor com espaços/caixa própria é normalizado."""
        get_user_model().objects.filter(pk=self.autor.pk).update(
            email='  Autor-Notif@IEB.org  ')
        _, _, mock_be = self._notificar()
        self.assertEqual(_mensagens(mock_be)[0].to, ['Autor-Notif@IEB.org'])

    # ─── P10 ───

    def test_autor_sem_email_valido_ou_sem_autor(self):
        """P10: sem e-mail válido/sem autor → nenhum PDF, só avisos."""
        casos = (
            ('email vazio', 'email', ''),
            ('email invalido', 'email', 'nao-e-email'),
            ('sem autor', 'usuario', None),
        )
        for nome, campo, valor in casos:
            with self.subTest(caso=nome):
                self._zerar_reserva()
                if campo == 'email':
                    get_user_model().objects.filter(
                        pk=self.autor.pk).update(email=valor)
                else:
                    AtividadeRegistro.objects.filter(
                        pk=self.rascunho.pk).update(usuario=None)
                resultado, mock_pdf, mock_be = self._notificar()
                mock_pdf.assert_not_called()
                self.assertIs(resultado, True)
                for msg in _mensagens(mock_be):
                    self.assertEqual(msg.attachments, [])
                    self.assertEqual(msg.to, ['org@parceiro.org'])
                self.rascunho.refresh_from_db()
                self.assertIsNotNone(self.rascunho.notificacao_enviada_em)

    # ─── P11 (documenta a pergunta aberta P6) ───

    def test_politica_literal_autor_inativo_ou_sem_vinculo_recebe(self):
        """P11: política literal — inativo/sem vínculo com e-mail recebe."""
        get_user_model().objects.filter(pk=self.autor.pk).update(
            is_active=False)
        _, _, mock_be = self._notificar()
        self.assertEqual(_mensagens(mock_be)[0].to, ['autor-notif@ieb.org'])
        self.assertTrue(_mensagens(mock_be)[0].attachments)
        get_user_model().objects.filter(pk=self.autor.pk).update(is_active=True)
        self._zerar_reserva()
        self.autor.membroequipe.delete()
        _, _, mock_be = self._notificar()
        self.assertEqual(_mensagens(mock_be)[0].to, ['autor-notif@ieb.org'])
        self.assertTrue(_mensagens(mock_be)[0].attachments)

    # ─── P12 ───

    def test_admin_finaliza_rascunho_de_outro(self):
        """P12: admin finaliza rascunho alheio → PDF vai para o autor."""
        admin = get_user_model().objects.create_user(
            'admin-notif', password='x', is_staff=True)
        admin.email = 'admin@ieb.org'
        admin.save()
        _vincular_usuario_equipe(admin)
        self.client.force_login(admin)
        with _patch_envio() as (mock_pdf, mock_be):
            with self.captureOnCommitCallbacks(execute=True):
                r = self.client.post(
                    f'/ieb/atividade/{self.rascunho.pk}/finalizar/',
                    HTTP_HOST='localhost')
        self.assertEqual(r.status_code, 302)
        msgs = _mensagens(mock_be)
        self.assertEqual(msgs[0].to, ['autor-notif@ieb.org'])
        self.assertTrue(msgs[0].attachments)
        for msg in msgs:
            self.assertNotIn('admin@ieb.org', msg.to)

    # ─── P13 ───

    def test_digitado_vazio_ou_invalido_ignorado(self):
        """P13: digitado vazio/inválido é descartado; só o autor recebe."""
        for valor in ('', 'nao-e-email'):
            with self.subTest(email=valor):
                self._zerar_reserva()
                AtividadeRegistro.objects.filter(
                    pk=self.rascunho.pk).update(email_organizacao=valor)
                _, _, mock_be = self._notificar()
                msgs = _mensagens(mock_be)
                self.assertEqual(len(msgs), 1)
                self.assertEqual(msgs[0].to, ['autor-notif@ieb.org'])
                self.assertTrue(msgs[0].attachments)

    # ─── P14 ───

    def test_sem_destinatario_nao_abre_smtp_nem_gera_pdf(self):
        """P14: sem autor e sem aviso → nem SMTP, nem PDF."""
        get_user_model().objects.filter(pk=self.autor.pk).update(email='')
        AtividadeRegistro.objects.filter(pk=self.rascunho.pk).update(
            email_organizacao='')
        resultado, mock_pdf, mock_be = self._notificar()
        mock_pdf.assert_not_called()
        mock_be.assert_not_called()

    # ─── P15 ───

    def test_corpo_autor_tem_link_de_acesso(self):
        """P15: corpo do autor traz o link de acesso com DOMAIN."""
        _, _, mock_be = self._notificar()
        self.assertIn(self._url_acesso(), _mensagens(mock_be)[0].body)

    # ─── P16 (senior item 9 + co-review item 6) ───

    def test_monitoring_email_invalido_descartado_com_warning(self):
        """P16: MONITORING_EMAIL inválido → WARNING sem endereço e o fluxo
        segue para autor e digitado; nenhum log contém endereço."""
        with override_settings(MONITORING_EMAIL='a@x.org,b@y.org'):
            with self.assertLogs('ieb', level='INFO') as logs:
                _, _, mock_be = self._notificar()
        formatador = logging.Formatter()
        avisos = [r for r in logs.records
                  if r.levelno == logging.WARNING
                  and 'MONITORING_EMAIL' in r.getMessage()]
        self.assertEqual(len(avisos), 1)
        self.assertEqual(
            avisos[0].getMessage(),
            'MONITORING_EMAIL inválido; aviso de monitoramento não enviado')
        for registro in logs.records:
            self.assertNotIn('@', formatador.format(registro))
        msgs = _mensagens(mock_be)
        self.assertEqual([m.to for m in msgs],
                         [['autor-notif@ieb.org'], ['org@parceiro.org']])
        self.assertTrue(msgs[0].attachments)
        for msg in msgs[1:]:
            self.assertEqual(msg.attachments, [])

    # ─── P17 (senior item 6) ───

    def test_digitado_invalido_loga_info_com_pk(self):
        """P17: digitado inválido é descartado com INFO contendo o pk,
        sem o endereço e sem o valor digitado."""
        AtividadeRegistro.objects.filter(pk=self.rascunho.pk).update(
            email_organizacao='nao-e-email')
        with self.assertLogs('ieb', level='INFO') as logs:
            _, _, mock_be = self._notificar()
        infos = [r for r in logs.records
                 if r.levelno == logging.INFO
                 and 'digitado' in r.getMessage()]
        self.assertEqual(len(infos), 1)
        mensagem = infos[0].getMessage()
        self.assertIn(f'pk={self.rascunho.pk}', mensagem)
        self.assertNotIn('@', mensagem)
        self.assertNotIn('nao-e-email', mensagem)
        msgs = _mensagens(mock_be)
        self.assertEqual([m.to for m in msgs], [['autor-notif@ieb.org']])
        self.assertTrue(msgs[0].attachments)
