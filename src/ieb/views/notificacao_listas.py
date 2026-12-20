"""Incorporação das listas de presença no PDF do autor (fatia 63.2, D5).

Passo A (`preparar_listas`): por lista, na ordem do `pk`, confere tamanho
contra o orçamento, classifica pela assinatura (extensão ignorada) e
decodifica para um bloco PDF validado — cada falha marca só aquela lista.

Passo B (`compor_anexo`): gera a página "Listas de presença", mescla base
+ página + blocos com pypdf e reconta contra o limite; estourou, sai a
última lista aceita (maior `pk`) e a página é regenerada, até caber ou
não restar lista incorporada (R2).

O limite só decide a incorporação (R1): o relatório base e, havendo
listas, a página, saem sempre — mesmo acima do limite. Sem listas, o
anexo é o próprio base, sem passar pelo pypdf (R3, decidido no caller).
"""
import contextlib
import contextvars
import logging
import os
import sys
import threading
from io import BytesIO

from PIL import Image, ImageOps
from pypdf import PdfReader, PdfWriter

logger = logging.getLogger(__name__)

_profundidade_supressao = contextvars.ContextVar('supressao_pypdf', default=0)


class _FiltroSilencioPypdf(logging.Filter):
    """Descarta registros de loggers `pypdf*` com a supressão ativa.

    Consulta a profundidade de aninhamento em `contextvars.ContextVar` —
    isolada por thread/tarefa. Nunca muta nível global: threads
    concorrentes não se afetam e sair do contexto não precisa restaurar
    nada (co-review 63.2, BLOCKER).
    """

    def filter(self, record):
        if _profundidade_supressao.get() == 0:
            return True
        nome = record.name
        return not (nome == 'pypdf' or nome.startswith('pypdf.'))


_filtro_silencio_pypdf = _FiltroSilencioPypdf()

_trava_instalacao = threading.Lock()


def _loggers_pypdf():
    """Nomes presentes do namespace pypdf que podem emitir registros.

    `sys.modules` cobre os módulos do pypdf já importados (o logger tem o
    mesmo nome do módulo — `logger_warning` faz `getLogger(__name__)` do
    chamador); `loggerDict` cobre loggers criados sob `pypdf` sem módulo
    visível correspondente.
    """
    nomes = {nome for nome in sys.modules
             if nome == 'pypdf' or nome.startswith('pypdf.')}
    nomes.update(nome for nome in list(logging.Logger.manager.loggerDict)
                 if nome == 'pypdf' or nome.startswith('pypdf.'))
    return nomes


def _instalar_filtro_silencio_pypdf():
    """Instala o filtro em TODOS os loggers `pypdf*` (idempotente).

    Filtros de logger NÃO propagam pela hierarquia: cada logger do
    namespace precisa do seu. Reavalia a cada entrada do contexto, então
    módulo importado depois também fica coberto na próxima entrada.
    """
    with _trava_instalacao:
        for nome in sorted(_loggers_pypdf()):
            log = logging.getLogger(nome)
            if _filtro_silencio_pypdf not in log.filters:
                log.addFilter(_filtro_silencio_pypdf)


INCORPORADA = 'ok'
ILEGIVEL = 'ilegivel'
FORMATO_NAO_SUPORTADO = 'formato_nao_suportado'
PDF_INVALIDO = 'pdf_invalido'
EXCEDE_LIMITE = 'excede_limite'

SITUACAO_TEXTO = {
    INCORPORADA: 'incorporada',
    FORMATO_NAO_SUPORTADO: 'formato não suportado',
    ILEGIVEL: 'arquivo ilegível',
    PDF_INVALIDO: 'PDF inválido ou protegido',
    EXCEDE_LIMITE: 'excede o limite',
}

_ASSINATURA_JPEG = b'\xff\xd8\xff'
_ASSINATURA_PNG = b'\x89PNG\r\n\x1a\n'


def _classificar(bytes_arquivo):
    """Formato só pela assinatura: 'pdf' | 'imagem' | None (D5)."""
    if b'%PDF-' in bytes_arquivo[:1024]:
        return 'pdf'
    if bytes_arquivo.startswith(_ASSINATURA_JPEG):
        return 'imagem'
    if bytes_arquivo.startswith(_ASSINATURA_PNG):
        return 'imagem'
    return None


@contextlib.contextmanager
def _sem_diagnosticos_pypdf():
    """Suprime os diagnósticos de log do pypdf (D9, co-review 63.2).

    O pypdf registra o conteúdo do arquivo em seus próprios avisos (ex.:
    `invalid pdf header: b'a@b.c'`), que escapariam da sanitização deste
    módulo durante o processamento de arquivo não confiável. Um filtro
    próprio, idempotente nos loggers `pypdf*`, descarta só registros
    desses loggers enquanto o contexto está ativo; a profundidade vive em
    `contextvars.ContextVar` — reentrante e isolada por thread/tarefa,
    sem tocar nível global nenhum (BLOCKER do co-review 63.2). Fora do
    contexto o filtro deixa passar; os WARNINGs sanitizados daqui
    (pk + código) continuam sempre.
    """
    _instalar_filtro_silencio_pypdf()
    token = _profundidade_supressao.set(_profundidade_supressao.get() + 1)
    try:
        yield
    finally:
        _profundidade_supressao.reset(token)


def _bloco_pdf(bytes_arquivo):
    """Round-trip pypdf do PDF legível e não cifrado → bytes validados."""
    with _sem_diagnosticos_pypdf():
        reader = PdfReader(BytesIO(bytes_arquivo))
        if reader.is_encrypted:
            raise ValueError('PDF cifrado não é incorporado')
        writer = PdfWriter()
        writer.append(reader)
        saida = BytesIO()
        writer.write(saida)
        return saida.getvalue()


def _bloco_imagem(bytes_arquivo):
    """Imagem decodificada de verdade → 1 página que cabe em A4."""
    imagem = Image.open(BytesIO(bytes_arquivo))
    imagem.load()
    imagem = ImageOps.exif_transpose(imagem).convert('RGB')
    saida = BytesIO()
    imagem.save(
        saida, 'PDF',
        resolution=max(72, imagem.width / 8.27, imagem.height / 11.69))
    return saida.getvalue()


def _logar_recusa(item, registro_pk, motivo, exc=None):
    """1 WARNING por lista recusada; sem nome de arquivo nem caminho (D9)."""
    detalhe = motivo if exc is None else f'{motivo} ({type(exc).__name__})'
    logger.warning(
        'Lista de presença pk=%s (registro pk=%s) não incorporada: %s',
        item['pk'], registro_pk, detalhe)


def preparar_listas(registro, restante):
    """Passo A: valida cada lista contra o orçamento `restante` (bytes).

    Devolve itens `[{'pk', 'numero', 'arquivo', 'registro_pk', 'situacao',
    'bloco'}]` — `bloco` só nas aceitas (provisoriamente `incorporada`).
    """
    itens = []
    for numero, lista in enumerate(
            registro.listas_presenca_set.all().order_by('pk'), start=1):
        item = {
            'pk': lista.pk,
            'numero': numero,
            'arquivo': os.path.basename(lista.arquivo.name),
            'registro_pk': registro.pk,
            'situacao': None,
            'bloco': None,
        }
        itens.append(item)
        try:
            tamanho = lista.arquivo.size
        except (OSError, ValueError):
            item['situacao'] = ILEGIVEL
            _logar_recusa(item, registro.pk, ILEGIVEL)
            continue
        if tamanho > restante:
            item['situacao'] = EXCEDE_LIMITE
            _logar_recusa(item, registro.pk, EXCEDE_LIMITE)
            continue
        try:
            with lista.arquivo.open('rb') as arquivo:
                bytes_arquivo = arquivo.read()
        except (OSError, ValueError):
            item['situacao'] = ILEGIVEL
            _logar_recusa(item, registro.pk, ILEGIVEL)
            continue
        formato = _classificar(bytes_arquivo)
        if formato is None:
            item['situacao'] = FORMATO_NAO_SUPORTADO
            _logar_recusa(item, registro.pk, FORMATO_NAO_SUPORTADO)
            continue
        try:
            bloco = (_bloco_pdf(bytes_arquivo) if formato == 'pdf'
                     else _bloco_imagem(bytes_arquivo))
        except Exception as exc:
            # pypdf/Pillow levantam erros heterogêneos com entrada
            # malformada e não confiável; a falha isola a lista (D5).
            item['situacao'] = PDF_INVALIDO if formato == 'pdf' else ILEGIVEL
            _logar_recusa(item, registro.pk, item['situacao'], exc)
            continue
        if len(bloco) > restante:
            item['situacao'] = EXCEDE_LIMITE
            _logar_recusa(item, registro.pk, EXCEDE_LIMITE)
            continue
        item['situacao'] = INCORPORADA
        item['bloco'] = bloco
        restante -= len(bloco)
    return itens


def mesclar_pdfs(partes):
    """Mescla as partes (bytes PDF) com `PdfWriter.append` → bytes."""
    with _sem_diagnosticos_pypdf():
        writer = PdfWriter()
        for parte in partes:
            writer.append(PdfReader(BytesIO(parte)))
        saida = BytesIO()
        writer.write(saida)
        return saida.getvalue()


def compor_anexo(base, itens, gerar_pagina, limite):
    """Passo B: página + mescla conferidas no PDF final (garantia da R2).

    `gerar_pagina(itens)` (fechamento em helpers_notificacao) gera a
    página "Listas de presença" com as situações atuais — `None` nela
    vira `RuntimeError` no caller. Estourou o limite, a última lista
    aceita (maior `pk`) passa a `excede o limite` e a página é
    regenerada e recontada. Roda no máximo `k + 1` vezes.
    """
    aceitas = [item for item in itens if item['situacao'] == INCORPORADA]
    while True:
        pagina = gerar_pagina(itens)
        final = mesclar_pdfs([base, pagina] + [i['bloco'] for i in aceitas])
        if len(final) <= limite or not aceitas:
            return final
        rebaixada = aceitas.pop()
        rebaixada['situacao'] = EXCEDE_LIMITE
        rebaixada['bloco'] = None
        _logar_recusa(rebaixada, rebaixada['registro_pk'], EXCEDE_LIMITE)
