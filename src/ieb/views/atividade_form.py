from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import redirect, render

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
    user_pode_acessar_formulario,
    user_pode_criar_no_projeto,
)
from .atividade_config import (
    _build_indicadores_config,
    _build_indicadores_config_legado,
)
from .atividade_indicadores import (
    _build_erros_fields_pessoas,
    _salvar_indicadores,
)
from .helpers import (
    _aplicar_usuarios_adicionais,
    _build_bound_state,
    _build_bound_state_from_instance,
    _build_bound_state_json,
    _build_instance_from_form_data,
    _derivar_equipe_projeto_do_usuario,
    _salvar_anexos_atividade,
)

__all__ = [
    'atividade_registro_view', 'atividade_registro_view_v2',
    '_atividade_registro_process', '_salvar_rascunho',
    '_render_form_v2_para_criacao', '_render_sem_equipe_response',
    '_validar_campos_obrigatorios_finalizacao',
    '_validar_usuario_pode_criar_no_projeto',
]


def _salvar_rascunho(request, form, template):
    """A1 v2: persiste o registro sem nenhuma validação.

    Decisão 2026-06-10: "Salvar Rascunho" aceita QUALQUER dado, inclusive
    formulários vazios. Não chama form.is_valid(). Cria/atualiza a instance
    diretamente via form.save(commit=False) e depois persiste.

    Após salvar, redireciona para o form v2 na mesma etapa (não pro detalhe),
    conforme decisão 2026-06-10 — o usuário fica no wizard com mensagem de sucesso.
    """
    with transaction.atomic():
        # A1 v2: form.save(commit=False) chama full_clean() que valida.
        # Precisamos pular full_clean() e montar a instance manualmente a
        # partir de form.cleaned_data (que pode estar vazio). Se não houver
        # cleaned_data (porque nunca validamos), construímos de form.data.
        if form.is_bound:
            try:
                # Pega o model class e os campos
                instance = form.save(commit=False)
            except ValueError:
                # full_clean() falhou — montar instance manualmente
                instance = _build_instance_from_form_data(form, request.user)
        else:
            instance = form.instance

        # F2 (A1 v2.1): SEMPRE garantir usuario=request.user.
        # Antes o usuario só era setado no caminho form.is_valid() (linha 805),
        # e rascunhos ficavam com usuario=NULL.
        instance.usuario = request.user

        # Garantir status de rascunho (defensivo)
        if not instance.pk:
            instance.status = AtividadeRegistro.STATUS_RASCUNHO
        # Auto-derivar equipe_projeto se veio vazio e projeto foi selecionado
        if (not instance.equipe_projeto_id
                and 'equipe_projeto' not in request.POST
                and getattr(instance, 'projeto_id', None)):
            instance.equipe_projeto = _derivar_equipe_projeto_do_usuario(
                request.user, instance.projeto
            )
        # D2 G1: bloquear rascunho em projeto sem vínculo de equipe
        if getattr(instance, 'projeto_id', None):
            if not user_pode_criar_no_projeto(request.user, instance.projeto):
                messages.error(request, 'Sua equipe não está vinculada a este projeto.')
                return _render_form_v2_para_criacao(request, form, template)
        # Bypass any model-level validation: chamar save direto sem full_clean
        instance.save()
        _salvar_anexos_atividade(instance, request.FILES)
        _aplicar_usuarios_adicionais(instance, request.POST)
        _salvar_indicadores(instance, request.POST)
        # M2M (form.save_m2m só funciona com instance válida)

    messages.success(request, 'Rascunho salvo com sucesso.')
    # Re-renderiza o form v2 com a instance persistida e bound_state
    # populado a partir dela (re-hydration server-side).
    form = AtividadeRegistroForm(instance=instance)
    bound_state = _build_bound_state_from_instance(instance)
    return _render_form_v2_para_criacao(
        request, form, template, bound_state=bound_state
    )


def _render_form_v2_para_criacao(request, form, template, bound_state=None):
    """Renderiza o template v2 com form vazio/com instance, com bound_state opcional."""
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
    return render(request, template, {
        'form': form,
        'indicadores_config': indicadores_config,
        'produtos_options': [{'value': p.id, 'label': p.nome} for p in produtos],
        'bound_state': bound_state or {},
        'bound_state_json': _build_bound_state_json(bound_state or {}),
    })


def _render_sem_equipe_response(request):
    if user_pode_acessar_formulario(request.user):
        return None
    return render(request, 'ieb_sem_equipe.html', {
        'usuario': request.user,
    }, status=403)


def _validar_campos_obrigatorios_finalizacao(form):
    required_fields = {
        'projeto': 'Projeto é obrigatório para finalizar.',
        'componente': 'Componente é obrigatório para finalizar.',
        'atividade': 'Atividade é obrigatório para finalizar.',
        'data_inicio': 'Data de início é obrigatória para finalizar.',
        'data_final': 'Data de encerramento é obrigatória para finalizar.',
        'descricao': 'Descrição é obrigatória para finalizar.',
        'local': 'Local de realização é obrigatório para finalizar.',
        'email_organizacao': 'E-mail para notificação é obrigatório para finalizar.',
    }
    for field_name, error_msg in required_fields.items():
        value = form.data.get(field_name, '').strip() if hasattr(form.data, 'get') else ''
        if not value:
            form.add_error(field_name, error_msg)

    # D07: validar mínimo 80 caracteres na descrição (só no finalizar)
    desc_value = form.data.get('descricao', '')
    if desc_value.strip() and len(desc_value.strip()) < 80:
        form.add_error('descricao', 'A descrição deve ter pelo menos 80 caracteres.')


def _validar_usuario_pode_criar_no_projeto(form, user):
    if form.instance.projeto_id:
        if not user_pode_criar_no_projeto(user, form.instance.projeto):
            form.add_error('projeto', 'Sua equipe não está vinculada a este projeto.')


def _atividade_registro_process(request, template='atividade_registro_form.html'):
    from .atividade_indicadores import _processar_indicadores
    sem_equipe_response = _render_sem_equipe_response(request)
    if sem_equipe_response is not None:
        return sem_equipe_response

    erros_indicadores = []
    erros_fields = []
    if request.method == 'POST':
        form = AtividadeRegistroForm(request.POST, request.FILES)
        submit_action = request.POST.get('submit_action', '')

        # ─── A1 v2 (decisão 2026-06-10): validação ZERO no rascunho ───
        if submit_action == 'salvar_rascunho':
            return _salvar_rascunho(request, form, template)

        # Demais caminhos: validação completa (só em "finalizar" explícito)
        if submit_action == 'finalizar':
            _validar_campos_obrigatorios_finalizacao(form)

        if form.is_valid():
            _validar_usuario_pode_criar_no_projeto(form, request.user)

        if form.is_valid():
            with transaction.atomic():
                form.instance.usuario = request.user
                if not form.instance.equipe_projeto_id and 'equipe_projeto' not in request.POST:
                    form.instance.equipe_projeto = _derivar_equipe_projeto_do_usuario(
                        request.user, form.instance.projeto
                    )
                submit_action = request.POST.get('submit_action', '')
                atividade_registro = form.save()
                _aplicar_usuarios_adicionais(atividade_registro, request.POST)
                if submit_action == 'finalizar':
                    atividade_registro.finalizar()

                _salvar_anexos_atividade(atividade_registro, request.FILES)

                erros_pessoas = _processar_indicadores(atividade_registro, request.POST)

                if erros_pessoas and submit_action == 'finalizar':
                    transaction.set_rollback(True)

            if erros_pessoas and submit_action == 'finalizar':
                erros_indicadores = erros_pessoas
                for e in erros_pessoas:
                    messages.error(request, e['erro'])
                erros_fields = _build_erros_fields_pessoas(erros_pessoas)
            else:
                # Issue #68 (D4): a notificação sai só na passagem a
                # finalizado, via on_commit agendado por finalizar().
                messages.success(request, 'Registro de atividade salvo com sucesso!')
                return redirect('atividade_registro_detalhe', pk=atividade_registro.pk)
        else:
            messages.error(request, f'Erro ao salvar: {form.errors.as_text()}')
    else:
        form = AtividadeRegistroForm()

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

    if 'v2' in template:
        indicadores_config = _build_indicadores_config()
    else:
        indicadores_config = _build_indicadores_config_legado(
            tis_list, ucs_list, pas_list, tucs_list,
            parcerias, produtos, contratos, leis,
        )

    produtos_options = [{'value': p.id, 'label': p.nome} for p in produtos]

    bound_state = _build_bound_state(form, erros_indicadores=erros_indicadores)
    return render(request, template, {
        'form': form,
        'indicadores_config': indicadores_config,
        'produtos_options': produtos_options,
        'bound_state': bound_state,
        'bound_state_json': _build_bound_state_json(bound_state),
        'erros_indicadores': erros_indicadores,
        'erros_fields': erros_fields,
    })


@login_required
def atividade_registro_view(request):
    return _atividade_registro_process(request, template='atividade_registro_form.html')


@login_required
def atividade_registro_view_v2(request):
    """Versão v2 do formulário de registro — mesmo processamento, novo template."""
    return _atividade_registro_process(request, template='atividade_registro_form_v2.html')
