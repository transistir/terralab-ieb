"""Permissões por ação para AtividadeRegistro (A1 — rascunho / editar / descartar).

Helpers separados por ação para evitar a ambiguidade de um único
`pode_editar(registro, user)`. Cada função reflete uma decisão de
produto fechada no plano A1 v2 (2026-06-10):

- Rascunho: o autor ativo OU admin editam.
- Rascunho: o autor ativo OU admin finalizam.
- Rascunho: SÓ o autor ativo descarta. (Admin não descarta por outro.)
- Finalizado: ninguém edita diretamente; autor OU admin podem reabrir.
- Deletado: ninguém interage pela UI comum.

D2 Grupo 1 (2026-06-12): adicionados helpers de visibilidade por equipe
e gate de formulário para usuário sem equipe vinculada.
"""

from ieb.utils.identidade import (
    get_membro_equipe,
    get_equipe_usuario,
    usuario_tem_equipe,
)


def is_admin(user):
    """True se o user é staff ou superuser do Django."""
    return bool(user and (user.is_staff or user.is_superuser))


def autor_ativo(registro):
    """True se o registro tem autor e esse autor está ativo."""
    autor = getattr(registro, 'usuario', None)
    return autor is not None and autor.is_active


def pode_editar_rascunho(registro, user):
    if not (user and user.is_authenticated):
        return False
    if registro.is_deleted:
        return False
    if not registro.is_rascunho:
        return False
    # D2 G1: admin precisa de equipe para editar
    if is_admin(user):
        return usuario_tem_equipe(user)
    if not autor_ativo(registro):
        return False
    return registro.usuario_id == user.id


def pode_finalizar(registro, user):
    # D2 G1: admin precisa de equipe para finalizar
    return pode_editar_rascunho(registro, user)


def pode_descartar(registro, user):
    # A1 v2 (2026-06-10): descarte permanece SÓ do autor. Admin não
    # descarta por outro usuário (preserva autonomia do autor).
    if not (user and user.is_authenticated):
        return False
    if registro.is_deleted:
        return False
    if not registro.is_rascunho:
        return False
    if not autor_ativo(registro):
        return False
    return registro.usuario_id == user.id


def pode_reabrir(registro, user):
    if not (user and user.is_authenticated):
        return False
    if registro.is_deleted:
        return False
    if registro.status != registro.STATUS_FINALIZADO:
        return False
    if is_admin(user):
        # D2 G1: admin precisa de equipe para reabrir
        return usuario_tem_equipe(user)
    return registro.usuario_id == user.id and autor_ativo(registro)


# ─── D2 Grupo 1 — Gates de acesso e visibilidade ───


def user_pode_acessar_formulario(user):
    """True se o user pode criar/editar/finalizar via formulário.

    Regras (D2 questionário 2026-06-12):
    - Usuário comum: precisa ter MembroEquipe vinculado.
    - Admin: também precisa ter MembroEquipe para criar/editar/finalizar.
    """
    if not (user and user.is_authenticated):
        return False
    return usuario_tem_equipe(user)


def user_pode_ver_registro(user, registro):
    """True se o user pode ver o registro no detalhe/listagem.

    Regras:
    - Finalizados: qualquer usuário autenticado pode ver.
    - Rascunhos: admin vê todos; usuário comum só vê da própria equipe.
    - Legados sem equipe_projeto: fallback por usuario=request.user.
    """
    if not (user and user.is_authenticated):
        return False
    # Finalizados: visíveis para todos autenticados
    if registro.is_finalizado:
        return True
    # Rascunhos: admin vê tudo
    if is_admin(user):
        return True
    # Autor sempre vê o próprio rascunho
    if registro.usuario_id == user.id:
        return True
    # Rascunhos de outros: verificar se pertence à mesma equipe
    ep = getattr(registro, 'equipe_projeto', None)
    if ep is not None:
        user_equipe = get_equipe_usuario(user)
        if user_equipe is not None:
            return ep.equipe_id == user_equipe.pk
    return False


def user_pode_ver_anexos(user, registro):
    """REGRA PROVISÓRIA (Issue #63, bloco J/Q6, 14/11/2026), válida até a
    issue de papéis por projeto: anexos (fotos e listas de presença) são
    visíveis para membros de uma EquipeProjeto do projeto do registro e
    para admin.

    Decisões embutidas, a confirmar com o gestor:
    - O autor NÃO tem passe próprio: quem saiu do projeto perde o acesso
      aos anexos, coerente com "papel no projeto". O passe do autor em
      `user_pode_ver_registro` continua valendo para o detalhe (o autor
      mantém 200 no próprio rascunho, mas sem os anexos).
    - Sem herança entre projeto pai e subprojeto: vale só o projeto
      exato do registro (o mais restritivo).
    - `equipe_adicional` (M2M de EquipeProjeto) não é critério separado;
      membros dessas equipes passam pela EquipeProjeto deles no projeto.
    """
    if not (user and user.is_authenticated):
        return False
    if registro.is_deleted:
        return False
    if not user_pode_ver_registro(user, registro):
        return False
    if is_admin(user):
        return True
    equipe = get_equipe_usuario(user)
    if equipe is None:
        return False
    from ieb.models import EquipeProjeto

    return EquipeProjeto.objects.filter(
        equipe=equipe, projeto_id=registro.projeto_id).exists()


def user_pode_criar_no_projeto(user, projeto):
    """True se o user pode criar registros no projeto.

    Regra: precisa existir EquipeProjeto(equipe=user.equipe, projeto=projeto).
    Admin com equipe pode criar em qualquer projeto.
    """
    if not user_pode_acessar_formulario(user):
        return False
    if is_admin(user):
        # Admin com equipe pode criar em qualquer projeto
        return True
    user_equipe = get_equipe_usuario(user)
    if user_equipe is None:
        return False
    from ieb.models import EquipeProjeto
    return EquipeProjeto.objects.filter(
        equipe=user_equipe, projeto=projeto
    ).exists()
