from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render

from ..forms import AtividadeRegistroForm
from ..models import (
    AtividadeRegistro,
    Parceria,
    Plano,
    TIs,
    UC,
    PA,
    TUC,
    Produto,
    Contrato,
    Lei,
    Modelo,
)
from ..utils.permissoes import (
    pode_editar_rascunho,
    user_pode_acessar_formulario,
)
from .atividade_config import _build_indicadores_config
from .atividade_form import _validar_campos_obrigatorios_finalizacao
from .atividade_indicadores import _salvar_indicadores
from .helpers import (
    _aplicar_usuarios_adicionais,
    _build_bound_state_from_instance,
    _build_bound_state_json,
    _build_instance_from_form_data,
    _salvar_anexos_atividade,
)

__all__ = [
    'atividade_registro_editar_view',
    '_render_form_v2_para_edicao',
]


@login_required
def atividade_registro_editar_view(request, pk):
    """GET/POST para editar um rascunho do usuário logado.

    A1 v2 (2026-06-10):
    - GET: renderiza form v2 com selects reidratados a partir da instance
      (T4: _build_bound_state_from_instance).
    - POST com submit_action='salvar_rascunho': validação ZERO (T3).
    - POST com submit_action='finalizar' (ou vazio): validação completa +
      chamada de registro.finalizar() (T5).
    - Projeto é FIXO: select de projeto renderiza como disabled na edição.
    Verifica `pode_editar_rascunho` antes de qualquer ação (T2b: admin também).
    """
    # D2 G1: bloquear formulário para usuário sem equipe
    if not user_pode_acessar_formulario(request.user):
        return render(request, 'ieb_sem_equipe.html', {
            'usuario': request.user,
        }, status=403)

    registro = get_object_or_404(AtividadeRegistro, pk=pk)
    if not pode_editar_rascunho(registro, request.user):
        return HttpResponseForbidden('Você não tem permissão para editar este registro.')

    if request.method == 'POST':
        submit_action = request.POST.get('submit_action', '')
        form = AtividadeRegistroForm(request.POST, request.FILES, instance=registro)

        # A1 v2: salvar_rascunho ignora validação (consistente com _salvar_rascunho)
        if submit_action == 'salvar_rascunho':
            with transaction.atomic():
                try:
                    instance = form.save(commit=False)
                except ValueError:
                    instance = _build_instance_from_form_data(form, registro.usuario or request.user)
                    # Issue #68: rascunho reconstruído não pode apagar o
                    # marcador de notificação já enviada (reabrir+finalizar
                    # não duplica o e-mail).
                    instance.notificacao_enviada_em = (
                        registro.notificacao_enviada_em)
                # F3 (A1 v2.1): garantir usuario apenas se NULL (registro legado).
                # NÃO sobrescreve autor original — admin pode editar drafts
                # de outros sem se tornar o novo autor.
                if instance.usuario_id is None:
                    instance.usuario = request.user
                if not instance.pk:
                    instance.status = AtividadeRegistro.STATUS_RASCUNHO
                instance.pk = registro.pk  # garantir que é atualização, não novo
                instance.save()
                _salvar_anexos_atividade(instance, request.FILES)
                _salvar_indicadores(instance, request.POST)
                _aplicar_usuarios_adicionais(instance, request.POST)
            messages.success(request, 'Rascunho atualizado com sucesso.')
            form = AtividadeRegistroForm(instance=instance)
            bound_state = _build_bound_state_from_instance(instance)
            return _render_form_v2_para_edicao(
                request, form, instance, bound_state=bound_state
            )

        # Finalizar: validação completa (só em "finalizar" explícito)
        if submit_action == 'finalizar':
            _validar_campos_obrigatorios_finalizacao(form)

        if form.is_valid():
            with transaction.atomic():
                registro = form.save()
                _salvar_anexos_atividade(registro, request.FILES)
                _aplicar_usuarios_adicionais(registro, request.POST)
                _salvar_indicadores(registro, request.POST)
                if submit_action == 'finalizar':
                    registro.finalizar()
            messages.success(request, 'Registro atualizado.')
            return redirect('atividade_registro_detalhe', pk=registro.pk)
    else:
        form = AtividadeRegistroForm(instance=registro)

    # GET ou POST com erros: renderiza com bound_state da instance
    bound_state = _build_bound_state_from_instance(registro)
    return _render_form_v2_para_edicao(
        request, form, registro, bound_state=bound_state
    )


def _render_form_v2_para_edicao(request, form, registro, bound_state=None):
    """Renderiza o template v2 com `form` ligado a uma instance existente.

    T4 (A1 v2): passa bound_state + bound_state_json para o template,
    reidratando os selects dependentes.
    """
    parcerias    = Parceria.objects.all()
    planos       = Plano.objects.all()
    tis_list     = TIs.objects.all()
    ucs_list     = UC.objects.all()
    pas_list     = PA.objects.all()
    tucs_list    = TUC.objects.all()
    produtos     = Produto.objects.all()
    contratos    = Contrato.objects.all()
    leis         = Lei.objects.all()
    modelos_existentes = Modelo.objects.all()
    indicadores_config = _build_indicadores_config()
    context = {
        'form': form,
        'indicadores_config': indicadores_config,
        'produtos_options': [{'value': p.id, 'label': p.nome} for p in produtos],
        'edicao_registro': registro,
        'modo_edicao': True,
        'bound_state': bound_state or {},
        'bound_state_json': _build_bound_state_json(bound_state or {}),
    }
    return render(request, 'atividade_registro_form_v2.html', context)
