"""Views protegidas para a mídia de anexos (Issue #63, fatia 63.1).

As rotas `/ieb/midia/...` recebem só o pk do anexo — o caminho no disco
sai sempre do banco (`FieldFile.name`). O nginx deixa de servir `/media/`
e toda a autorização e entrega passam por aqui; a regra de quem pode ver
fica em `ieb.utils.permissoes.user_pode_ver_anexos` (REGRA PROVISÓRIA).

Todas as falhas (pk inexistente, registro excluído, sem permissão,
arquivo ausente/inválido/malicioso) viram RESPOSTA dentro da view —
nunca `Http404`/`PermissionDenied`, que escapariam do `@never_cache`
externo e sairiam sem `Cache-Control: no-store` (v2 §2.3).
"""
import logging
import mimetypes
import os
import stat

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.exceptions import SuspiciousFileOperation
from django.http import FileResponse, HttpResponseForbidden, HttpResponseNotFound
from django.views.decorators.cache import never_cache
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.http import require_safe

from ..models import AtividadeRegistroFoto, AtividadeRegistroListaPresenca
from ..utils.permissoes import user_pode_ver_anexos

logger = logging.getLogger(__name__)

__all__ = ['midia_foto', 'midia_foto_miniatura', 'midia_lista_presenca']

# Inline só com estes tipos (por `mimetypes.guess_type`, sem encoding);
# qualquer outro vai como attachment + octet-stream — a lista de presença
# não tem validação de tipo no upload e um .html/.svg inline na mesma
# origem seria XSS armazenado (v1 §2.3).
TIPOS_INLINE = {
    'image/jpeg',
    'image/png',
    'image/gif',
    'image/webp',
    'application/pdf',
}

# O_NOFOLLOW: componente final virou symlink depois da checagem → 404.
_FLAGS = os.O_RDONLY | getattr(os, 'O_NOFOLLOW', 0) | getattr(os, 'O_CLOEXEC', 0)


class _AnexoIndisponivel(Exception):
    """Sinaliza 404; a view captura e devolve HttpResponseNotFound."""


class _RespostaArquivo(FileResponse):
    """FileResponse com close() idempotente.

    Fechar a MESMA resposta duas vezes (o client de teste fecha depois de
    consumir `streaming_content`; alguns servidores WSGI também chamam
    close() duas vezes) não deve refire `request_finished`: dentro de um
    TestCase o `close_old_connections` da segunda chamada vê autocommit
    divergente no bloco atômico corrente e fecha a conexão de banco,
    quebrando as consultas seguintes. O primeiro close continua completo
    (resource closers do arquivo e sinal); os seguintes são no-op.
    """

    def close(self):
        if getattr(self, '_close_efetuada', False):
            return
        self._close_efetuada = True
        super().close()


def _dentro(base, alvo):
    """True se `alvo` está estritamente dentro de `base` (ambos realpath).

    commonpath compara por componentes: '/m/fotos_bak' NÃO está em
    '/m/fotos' (startswith diria que está).
    """
    try:
        return alvo != base and os.path.commonpath([base, alvo]) == base
    except ValueError:  # caminhos de natureza diferente
        return False


def _abrir_descritor(caminho):
    """Ponto único de open (o T17 simula a corrida com patch neste nome)."""
    return os.open(caminho, _FLAGS)


def _abrir_anexo(fieldfile):
    """Devolve (arquivo binário aberto, nome p/ Content-Disposition) ou
    levanta `_AnexoIndisponivel`.

    PREMISSA: MEDIA_ROOT e as subpastas são escritas só pela aplicação
    (uploads via FileSystemStorage). Nenhum usuário ou processo externo
    cria symlinks ou troca diretórios ali. Sob essa premissa:
      - nome vazio/ausente                      → 404
      - '../x' ou absoluto (safe_join)          → 404 + warning
      - realpath fora de MEDIA_ROOT/<upload_to> → 404 + warning
        (pega symlink plantado e irmão de prefixo semelhante)
      - componente final virou symlink depois da checagem → O_NOFOLLOW → 404
      - arquivo apagado entre checagem e open, diretório, sem permissão → 404
      - não é arquivo regular (fstat)           → 404
    A troca de um diretório INTERMEDIÁRIO entre realpath e open fica fora
    do modelo de ameaça: exigiria escrita no volume de mídia.
    """
    nome = getattr(fieldfile, 'name', '') or ''
    if not nome:
        raise _AnexoIndisponivel
    try:
        caminho = fieldfile.path  # FileSystemStorage.path → safe_join
    except SuspiciousFileOperation:
        logger.warning('Anexo com caminho inválido no banco: %r', nome)
        raise _AnexoIndisponivel
    upload_to = fieldfile.field.upload_to
    base = os.path.realpath(os.path.join(settings.MEDIA_ROOT, upload_to))
    real = os.path.realpath(caminho)
    if not _dentro(base, real):
        logger.warning('Anexo fora de %s: %r', upload_to, nome)
        raise _AnexoIndisponivel
    try:
        fd = _abrir_descritor(real)
    except OSError:  # FileNotFound, IsADirectory, Permission, ELOOP (symlink)
        raise _AnexoIndisponivel
    try:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise _AnexoIndisponivel
        return os.fdopen(fd, 'rb'), os.path.basename(nome)
    except BaseException:
        os.close(fd)
        raise


def _responder(fieldfile):
    """FileResponse: inline só para TIPOS_INLINE; attachment caso contrário.

    Propaga `_AnexoIndisponivel` — quem decide 404 ou o fallback da
    miniatura é `_atender`.
    """
    fh, nome = _abrir_anexo(fieldfile)
    tipo, _encoding = mimetypes.guess_type(nome)
    if tipo not in TIPOS_INLINE:
        return _RespostaArquivo(
            fh, as_attachment=True, filename=nome,
            content_type='application/octet-stream')
    return _RespostaArquivo(fh, filename=nome, content_type=tipo)


def _carregar_anexo(model, pk):
    """Anexo pelo `_base_manager` e o registro por trás do FK.

    O FK resolve via `_base_manager`, então um registro com soft delete é
    alcançável — por isso a checagem explícita de `is_deleted` (404 até
    para admin).
    """
    try:
        anexo = model._base_manager.select_related(
            'atividade_registro').get(pk=pk)
    except model.DoesNotExist:
        raise _AnexoIndisponivel
    if anexo.atividade_registro.is_deleted:
        raise _AnexoIndisponivel
    return anexo


def _atender(request, model, campo, pk):
    """Leitura → autorização → resposta. Falhas viram 404/403, nunca exceção."""
    try:
        anexo = _carregar_anexo(model, pk)
    except _AnexoIndisponivel:
        return HttpResponseNotFound()
    if not user_pode_ver_anexos(request.user, anexo.atividade_registro):
        return HttpResponseForbidden()
    try:
        if campo == 'foto_thumbnail':
            # Miniatura vazia, apagada ou fora da pasta cai para o original.
            try:
                return _responder(anexo.foto_thumbnail)
            except _AnexoIndisponivel:
                campo = 'foto'
        return _responder(getattr(anexo, campo))
    except _AnexoIndisponivel:
        return HttpResponseNotFound()


@never_cache            # mais externo: no-store também no 302, 403, 404 e 405
@require_safe           # GET/HEAD; POST → 405
@login_required         # 302 → /accounts/login/?next=...
@xframe_options_sameorigin
def midia_foto(request, pk):
    """Foto original do anexo (pk de AtividadeRegistroFoto)."""
    return _atender(request, AtividadeRegistroFoto, 'foto', pk)


@never_cache
@require_safe
@login_required
@xframe_options_sameorigin
def midia_foto_miniatura(request, pk):
    """Miniatura da foto; sem miniatura no disco, cai para a original."""
    return _atender(request, AtividadeRegistroFoto, 'foto_thumbnail', pk)


@never_cache
@require_safe
@login_required
@xframe_options_sameorigin
def midia_lista_presenca(request, pk):
    """Lista de presença (pk de AtividadeRegistroListaPresenca)."""
    return _atender(request, AtividadeRegistroListaPresenca, 'arquivo', pk)
