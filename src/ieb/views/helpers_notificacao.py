"""Notificação de finalização: PDF completo ao autor, aviso aos demais.

Fatia 63.2 (Issue #63): o autor com e-mail válido na conta recebe o
relatório + página "Listas de presença" + conteúdo das listas (dentro do
limite configurável); `email_organizacao` e `MONITORING_EMAIL` recebem
um aviso institucional com link — sem anexo e sem dados do registro.

Política e formatos vivem em `notificacao_politica`; a incorporação das
listas, em `notificacao_listas`. Aqui fica só a orquestração (D7).
"""

import logging

from django.conf import settings
from django.core.mail import EmailMessage
from django.core.mail.backends.smtp import EmailBackend
from django.utils import timezone

from ..models import (
    AtividadeRegistro, AtividadeRegistroModelo,
    Pessoas, Organizacoes, Area, AreasProtegidas, Evento,
    Fundo, Parcerias, Planos, Produtos, Contratos, Leis, Mobilizados,
)
from . import notificacao_politica as politica
from .helpers_utils import gerar_pdf
from .notificacao_listas import (
    INCORPORADA,
    SITUACAO_TEXTO,
    compor_anexo,
    preparar_listas,
)

logger = logging.getLogger(__name__)

_LIMITE_PDF_PADRAO = 15 * 1024 * 1024


class NotificacaoIncompleta(RuntimeError):
    """O backend confirmou menos entregas do que mensagens no lote (D7)."""


def _contexto_pdf(registro):
    """Contexto do template do relatório base."""
    return {
        'atividade_registro': registro,
        'fotos': registro.fotos_set.all(),
        'listas_presenca': registro.listas_presenca_set.all(),
        'pessoas': Pessoas.objects.filter(atividade_registro=registro),
        'organizacoes': Organizacoes.objects.filter(atividade_registro=registro),
        'area': Area.objects.filter(atividade_registro=registro),
        'areas_protegidas': AreasProtegidas.objects.filter(atividade_registro=registro),
        'eventos': Evento.objects.filter(atividade_registro=registro),
        'fundos': Fundo.objects.filter(atividade_registro=registro),
        'parcerias': Parcerias.objects.filter(atividade_registro=registro).first(),
        'planos': Planos.objects.filter(atividade_registro=registro).select_related('plano'),
        'produtos': Produtos.objects.filter(atividade_registro=registro).first(),
        'contratos': Contratos.objects.filter(atividade_registro=registro).first(),
        'leis': Leis.objects.filter(atividade_registro=registro).first(),
        'mobilizados': Mobilizados.objects.filter(atividade_registro=registro).first(),
        'modelos': AtividadeRegistroModelo.objects.filter(atividade_registro=registro).select_related('modelo'),
    }


def _gerar_pagina_listas(url):
    """Fechamento do passo B: página "Listas de presença" (D3/D5)."""
    def gerar_pagina(itens):
        contexto = {
            'itens': [
                {'numero': item['numero'],
                 'arquivo': item['arquivo'],
                 'situacao': SITUACAO_TEXTO[item['situacao']]}
                for item in itens
            ],
            'total_incorporadas': sum(
                1 for item in itens if item['situacao'] == INCORPORADA),
            'total_nao_incorporadas': sum(
                1 for item in itens if item['situacao'] != INCORPORADA),
            'url_acesso': url,
        }
        pagina = gerar_pdf('atividade_registro_pdf_listas.html', contexto)
        if pagina is None:
            raise RuntimeError('Erro ao gerar a página de listas de presença.')
        return pagina
    return gerar_pagina


def _pdf_completo(registro, url):
    """Anexo do autor: base + página de listas + listas (D3/D5).

    Sem listas, o anexo é exatamente o PDF base — mesmos bytes, sem
    pypdf (R3). Com listas, o passo B garante `len(anexo) <= limite`
    quando há ao menos uma lista incorporada (R2).
    """
    base = gerar_pdf('atividade_registro_pdf.html', _contexto_pdf(registro))
    if base is None:
        raise RuntimeError('Erro ao gerar o PDF do relatório.')
    limite = getattr(
        settings, 'NOTIFICACAO_LIMITE_PDF_BYTES', _LIMITE_PDF_PADRAO)
    itens = preparar_listas(registro, limite - len(base))
    if not itens:
        return base, itens
    anexo = compor_anexo(
        base, itens, _gerar_pagina_listas(url), limite)
    return anexo, itens


def _resumo_listas(itens):
    """Frase do corpo do autor sobre a incorporação (D4)."""
    if not itens:
        return ''
    incorporadas = sum(
        1 for item in itens if item['situacao'] == INCORPORADA)
    nao_incorporadas = len(itens) - incorporadas
    partes = []
    if incorporadas:
        partes.append(
            f' As {incorporadas} lista(s) de presença foram incorporadas '
            'ao final do PDF.')
    if nao_incorporadas:
        partes.append(
            f' {nao_incorporadas} lista(s) não puderam ser incorporadas '
            '(formato, leitura ou tamanho); acesse-as pelo link abaixo.')
    return ''.join(partes)


def _enviar_lote(mensagens):
    """Um único backend SMTP e um único send_messages (D1/D7)."""
    backend = EmailBackend(
        host=settings.EMAIL_HOST,
        port=settings.EMAIL_PORT,
        username=settings.EMAIL_HOST_USER,
        password=settings.EMAIL_HOST_PASSWORD,
        use_tls=settings.EMAIL_USE_TLS,
        fail_silently=False,
    )
    enviados = backend.send_messages(mensagens)
    if enviados != len(mensagens):
        raise NotificacaoIncompleta(
            f'{enviados} de {len(mensagens)} mensagens enviadas')


def enviar_email_notificacao(atividade_registro_id, email_organizacao):
    """Lote de 1 a 3 mensagens: autor primeiro, depois os avisos (D7).

    `DOMAIN` inválido levanta antes de gerar o PDF e de abrir o SMTP
    (fail-closed). Qualquer exceção propaga para `notificar_finalizacao`,
    que libera a reserva.
    """
    registro = AtividadeRegistro.objects.select_related(
        'usuario', 'projeto', 'atividade', 'subatividade',
        'equipe_projeto__equipe',
    ).get(id=atividade_registro_id)
    email_do_autor = politica.email_autor(registro)
    avisos = politica.destinatarios_aviso(
        email_organizacao, email_do_autor, registro.pk)
    if not email_do_autor and not avisos:
        logger.info(
            'Registro pk=%s: sem destinatário para notificar; nenhum '
            'e-mail enviado', registro.pk)
        return
    url = politica.link_registro(registro)
    mensagens = []
    if email_do_autor:
        anexo, itens = _pdf_completo(registro, url)
        mensagem = EmailMessage(
            subject=politica.ASSUNTO_AUTOR,
            body=politica.corpo_autor(registro, url, _resumo_listas(itens)),
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[email_do_autor],
        )
        mensagem.attach(
            politica.nome_pdf(registro), anexo, 'application/pdf')
        mensagens.append(mensagem)
    else:
        logger.info(
            'Registro pk=%s: autor sem e-mail válido na conta; PDF '
            'completo não enviado', registro.pk)
    for destino in avisos:
        mensagens.append(EmailMessage(
            subject=politica.assunto_aviso(registro.pk),
            body=politica.corpo_aviso(registro.pk, url),
            from_email=settings.DEFAULT_FROM_EMAIL,
            to=[destino],
        ))
    _enviar_lote(mensagens)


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
    except Exception as exc:
        # D9: sem traceback e sem a mensagem da exceção — mensagens e
        # tracebacks de SMTP/arquivo podem conter endereços e nomes de
        # arquivo. Diagnóstico: pk + classe da exceção.
        logger.error(
            'Falha ao enviar notificação de finalização do registro pk=%s (%s)',
            atividade_registro_id, type(exc).__name__,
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
