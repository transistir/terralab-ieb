"""Política da notificação de finalização (fatia 63.2 — D2, D4, D6).

Quem recebe o quê:
- o autor do registro (e-mail válido na conta, `registro.usuario.email`)
  recebe 1 e-mail com o PDF completo — mesmo que um admin tenha
  finalizado, e sem conferir `is_active` nem papel no projeto (P6 aberta);
- `email_organizacao` (digitado) e `MONITORING_EMAIL` recebem 1 aviso
  institucional cada, sem anexo e sem nenhum dado do registro;
- o link do aviso exige login e papel no projeto (rota de acesso).
"""
import logging
import re
import unicodedata

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.core.validators import validate_email
from django.urls import reverse

logger = logging.getLogger(__name__)

ASSUNTO_AUTOR = (
    'TerraLab: relatório do seu registro de atividade (confidencial)')

_ROTULO = re.compile(r'[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?')
_PORTA = re.compile(r'[1-9][0-9]{0,4}')


def normalizar_email(valor):
    """`(valor or '').strip()`; vazio ou inválido → None; grafia original."""
    texto = (valor or '').strip()
    if not texto:
        return None
    try:
        validate_email(texto)
    except ValidationError:
        return None
    return texto


def chave_email(email):
    """Chave de comparação/deduplicação: caixa irrelevante."""
    return email.lower()


def email_autor(registro):
    """E-mail válido na conta do autor; None sem autor ou sem e-mail."""
    if not registro.usuario_id:
        return None
    return normalizar_email(registro.usuario.email)


def destinatarios_aviso(email_organizacao, email_do_autor, registro_pk=None):
    """[digitado, monitor] normalizados, deduplicados e sem o autor (P5).

    Configuração ruim não derruba o envio: o digitado inválido (não
    vazio) é descartado com INFO com o pk e o MONITORING_EMAIL inválido
    com WARNING — sempre sem o endereço no log (D9, revisão 63.2).
    Vazio = não configurado, sem log.
    """
    digitado = normalizar_email(email_organizacao)
    if digitado is None and (email_organizacao or '').strip():
        logger.info(
            'Registro pk=%s: e-mail digitado inválido; aviso institucional '
            'não enviado', registro_pk)
    monitor_bruto = getattr(settings, 'MONITORING_EMAIL', None)
    monitor = normalizar_email(monitor_bruto)
    if monitor is None and (monitor_bruto or '').strip():
        logger.warning(
            'MONITORING_EMAIL inválido; aviso de monitoramento não enviado')
    chave_do_autor = (
        chave_email(email_do_autor) if email_do_autor else None)
    vistos = set()
    destinos = []
    for email in (digitado, monitor):
        if email is None:
            continue
        chave = chave_email(email)
        if chave == chave_do_autor or chave in vistos:
            continue
        vistos.add(chave)
        destinos.append(email)
    return destinos


def assunto_aviso(pk):
    return f'TerraLab: registro de atividade nº {pk} finalizado'


def corpo_aviso(pk, url):
    """Aviso institucional: texto fixo, só nº do registro + link (D4/G6)."""
    return (
        'Olá,\n\n'
        f'O registro de atividade nº {pk} foi finalizado no TerraLab.\n\n'
        f'Acesse: {url}\n\n'
        'O acesso exige login no TerraLab e papel no projeto do registro. '
        'Por proteção de dados pessoais, este aviso não traz anexos nem '
        'dados do registro.'
    )


def corpo_autor(registro, url, resumo_listas):
    """Corpo do autor: pode citar o registro — o PDF já vai completo."""
    return (
        'Olá,\n\n'
        'Seu registro de atividade foi finalizado. Em anexo está o '
        'relatório completo em PDF.\n\n'
        f'Projeto: {registro.projeto}\n'
        f'Atividade: {registro.atividade}\n'
        f'Data de Início: {registro.data_inicio}\n'
        f'Data Final: {registro.data_final}\n'
        f'Descrição: {registro.descricao}\n'
        f'Local: {registro.local}\n'
        f'{resumo_listas}\n'
        f'Acesse o registro: {url}\n\n'
        'CONFIDENCIAL — DADOS PESSOAIS SENSÍVEIS. Este e-mail e o PDF '
        'anexo contêm dados pessoais de participantes (fotos e listas de '
        'presença), protegidos pela LGPD (Lei nº 13.709/2018). Foram '
        'enviados só para você, autor do registro. Não repasse, não '
        'publique e não compartilhe este arquivo.'
    )


def _domain_valido(valor):
    """`host[:porta]` do DOMAIN, rótulo a rótulo (D6).

    Rótulos de 1–63 caracteres alfanuméricos com hífen só no meio, sem
    rótulo vazio; rótulo único só `localhost`; porta 1–65535 sem zero à
    esquerda; host de até 253 caracteres.
    """
    host, tem_porta, porta = (valor or '').partition(':')
    if tem_porta and not (_PORTA.fullmatch(porta) and int(porta) <= 65535):
        return False
    if not host or len(host) > 253:
        return False
    rotulos = host.split('.')
    if len(rotulos) == 1 and host.lower() != 'localhost':
        return False
    return all(_ROTULO.fullmatch(rotulo) for rotulo in rotulos)


def link_registro(registro):
    """URL absoluta da rota de acesso, fail-closed para DOMAIN ruim (D6).

    É calculado antes de gerar o PDF e de abrir o SMTP: nunca sai aviso
    sem link. Não depende de request.
    """
    dominio = getattr(settings, 'DOMAIN', '')
    if not _domain_valido(dominio):
        raise ImproperlyConfigured(
            'DOMAIN ausente ou inválido: link do registro indisponível')
    esquema = 'https' if settings.USE_HTTPS else 'http'
    return (f'{esquema}://{dominio}' + reverse(
        'atividade_registro_acesso', kwargs={'pk': registro.pk}))


def nome_pdf(registro):
    """Nome do anexo do autor — formato inalterado (T19)."""
    partes = [
        _slug(registro.projeto.nome_fant),
        _slug(registro.atividade.codigo),
    ]
    if registro.subatividade:
        partes.append(_slug(registro.subatividade.codigo))
    partes.append(registro.data_inicio.strftime('%Y%m%d'))
    # Issue #68 (§C): equipe_projeto é nullable — sem equipe, o segmento
    # da equipe sai do nome do PDF em vez de quebrar o envio.
    if registro.equipe_projeto_id:
        partes.append(_slug(registro.equipe_projeto.equipe.nome))
    return '_'.join(partes) + '.pdf'


def _slug(text):
    text = unicodedata.normalize(
        'NFKD', str(text)).encode('ascii', 'ignore').decode('ascii')
    text = re.sub(r'[^\w]', '_', text)
    return re.sub(r'_+', '_', text).strip('_')
