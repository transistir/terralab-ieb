"""Notificação por e-mail: gerar PDF do relatório e enviar para destinatários."""

import logging
import unicodedata
import re

from django.core.mail import EmailMessage
from django.core.mail.backends.smtp import EmailBackend
from django.conf import settings
from django.utils import timezone

from ..models import (
    AtividadeRegistro, AtividadeRegistroModelo,
    Pessoas, Organizacoes, Area, AreasProtegidas, Evento, Rede,
    Fundo, Parcerias, Planos, Produtos, Contratos, Leis, Mobilizados,
)
from .helpers_utils import gerar_pdf

logger = logging.getLogger(__name__)


def enviar_email_notificacao(atividade_registro_id, email_organizacao):
    atividade_registro = AtividadeRegistro.objects.get(id=atividade_registro_id)

    pdf_context = {
        'atividade_registro': atividade_registro,
        'fotos': atividade_registro.fotos_set.all(),
        'listas_presenca': atividade_registro.listas_presenca_set.all(),
        'pessoas': Pessoas.objects.filter(atividade_registro=atividade_registro),
        'organizacoes': Organizacoes.objects.filter(atividade_registro=atividade_registro),
        'area': Area.objects.filter(atividade_registro=atividade_registro),
        'areas_protegidas': AreasProtegidas.objects.filter(atividade_registro=atividade_registro),
        'eventos': Evento.objects.filter(atividade_registro=atividade_registro),
        'fundos': Fundo.objects.filter(atividade_registro=atividade_registro),
        'parcerias': Parcerias.objects.filter(atividade_registro=atividade_registro).first(),
        'planos': Planos.objects.filter(atividade_registro=atividade_registro).select_related('plano'),
        'produtos': Produtos.objects.filter(atividade_registro=atividade_registro).first(),
        'contratos': Contratos.objects.filter(atividade_registro=atividade_registro).first(),
        'leis': Leis.objects.filter(atividade_registro=atividade_registro).first(),
        'mobilizados': Mobilizados.objects.filter(atividade_registro=atividade_registro).first(),
        'modelos': AtividadeRegistroModelo.objects.filter(atividade_registro=atividade_registro).select_related('modelo'),
    }

    pdf_content = gerar_pdf('atividade_registro_pdf.html', pdf_context)

    if pdf_content is None:
        raise RuntimeError('Erro ao gerar o PDF do relatório.')

    backend = EmailBackend(
        host=settings.EMAIL_HOST,
        port=settings.EMAIL_PORT,
        username=settings.EMAIL_HOST_USER,
        password=settings.EMAIL_HOST_PASSWORD,
        use_tls=settings.EMAIL_USE_TLS,
        fail_silently=False,
    )

    subject = 'Novo Registro de Atividade'
    message = f"""
    Um novo registro de atividade foi feito:

    Projeto: {atividade_registro.projeto}
    Atividade: {atividade_registro.atividade}
    Data de Início: {atividade_registro.data_inicio}
    Data Final: {atividade_registro.data_final}
    Descrição: {atividade_registro.descricao}
    Local: {atividade_registro.local}

    Em anexo está o relatório detalhado em PDF.

    Por favor, veja os detalhes no sistema.
    """

    recipient_list = []
    if email_organizacao:
        recipient_list.append(email_organizacao)
    if getattr(settings, 'MONITORING_EMAIL', None):
        recipient_list.append(settings.MONITORING_EMAIL)
    recipient_list = list(dict.fromkeys(recipient_list))

    email = EmailMessage(
        subject=subject,
        body=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=recipient_list,
        connection=backend
    )

    def _slug(text):
        text = unicodedata.normalize('NFKD', str(text)).encode('ascii', 'ignore').decode('ascii')
        text = re.sub(r'[^\w]', '_', text)
        return re.sub(r'_+', '_', text).strip('_')

    ar = atividade_registro
    partes = [_slug(ar.projeto.nome_fant), _slug(ar.atividade.codigo)]
    if ar.subatividade:
        partes.append(_slug(ar.subatividade.codigo))
    partes.append(ar.data_inicio.strftime('%Y%m%d'))
    # Issue #68 (§C): equipe_projeto é nullable — sem equipe, o segmento da
    # equipe sai do nome do PDF em vez de quebrar o envio.
    if ar.equipe_projeto_id:
        partes.append(_slug(ar.equipe_projeto.equipe.nome))
    pdf_filename = '_'.join(partes) + '.pdf'

    email.attach(pdf_filename, pdf_content, 'application/pdf')
    email.send()


def _liberar_reserva(registro_id, marcado_em):
    """Desfaz só a própria reserva (não apaga a de outra execução)."""
    AtividadeRegistro.all_objects.filter(
        pk=registro_id, notificacao_enviada_em=marcado_em,
    ).update(notificacao_enviada_em=None)


def notificar_finalizacao(atividade_registro_id):
    """Issue #68: no máximo 1 envio com sucesso por registro. Nunca propaga
    exceção do envio nem da liberação. Chamada via on_commit por finalizar()."""
    marcado_em = timezone.now()
    reservado = AtividadeRegistro.objects.filter(
        pk=atividade_registro_id,
        status=AtividadeRegistro.STATUS_FINALIZADO,
        notificacao_enviada_em__isnull=True,
    ).update(notificacao_enviada_em=marcado_em)
    if not reservado:
        if not AtividadeRegistro.all_objects.filter(pk=atividade_registro_id).exists():
            logger.warning(
                'Notificação de finalização ignorada: registro pk=%s inexistente',
                atividade_registro_id,
            )
        else:
            logger.info(
                'Notificação de finalização não enviada: registro pk=%s já '
                'notificado, não finalizado ou descartado', atividade_registro_id,
            )
        return False
    try:
        email_organizacao = AtividadeRegistro.objects.values_list(
            'email_organizacao', flat=True,
        ).get(pk=atividade_registro_id)
        enviar_email_notificacao(atividade_registro_id, email_organizacao)
    except Exception:
        logger.exception(
            'Falha ao enviar notificação de finalização do registro pk=%s',
            atividade_registro_id,
        )
        try:
            _liberar_reserva(atividade_registro_id, marcado_em)
        except Exception:
            logger.exception(
                'Falha ao liberar a reserva da notificação do registro pk=%s: '
                'notificacao_enviada_em ficou preenchido sem envio; zerar '
                'manualmente para permitir novo envio', atividade_registro_id,
            )
        return False
    logger.info('Notificação de finalização enviada: registro pk=%s',
                atividade_registro_id)
    return True
