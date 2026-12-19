"""Construção de bound state para o template v2 (selects reidratados)."""

from django.contrib.auth import get_user_model

from ..models import (
    Projeto, Componente, Atividade,
    EquipeProjeto, MembroEquipe,
    Pessoas, Organizacoes, Area, Fundo, Planos,
)
from .helpers_form_utils import _first_error_step


def _build_bound_state(form, erros_indicadores=None):
    if not form.is_bound:
        return {}
    indicadores = {}
    for key in form.data:
        if key.startswith('indicadores_'):
            values = form.data.getlist(key)
            indicadores[key] = values[0] if len(values) == 1 else values

    projeto_id = form.data.get('projeto', '')
    componente_id = form.data.get('componente', '')
    atividade_id = form.data.get('atividade', '')

    from ..models import Subatividade

    projeto_options = form.fields['projeto'].queryset
    componente_options = (
        Componente.objects.filter(projeto_id=projeto_id).order_by('codigo')
        if projeto_id and str(projeto_id).isdigit() else Componente.objects.none()
    )
    atividade_options = (
        Atividade.objects.filter(componente_id=componente_id).order_by('codigo')
        if componente_id and str(componente_id).isdigit() else Atividade.objects.none()
    )
    subatividade_options = (
        Subatividade.objects.filter(atividade_id=atividade_id).order_by('id')
        if atividade_id and str(atividade_id).isdigit() else Subatividade.objects.none()
    )
    equipe_projeto_options = (
        EquipeProjeto.objects.filter(projeto_id=projeto_id)
        if projeto_id and str(projeto_id).isdigit() else EquipeProjeto.objects.none()
    )

    return {
        'projeto': projeto_id,
        'componente': componente_id,
        'atividade': atividade_id,
        'subatividade': form.data.get('subatividade', ''),
        'subatividade_outro': form.data.get('subatividade_outro', ''),
        'sem_controle_lista': 'on' if form.data.get('sem_controle_lista') == 'on' else '',
        'equipe_projeto': form.data.get('equipe_projeto', ''),
        'equipe_adicional': form.data.getlist('equipe_adicional'),
        'indicadores': indicadores,
        'step': _first_error_step(form, erros_indicadores),
        'projeto_options': projeto_options,
        'componente_options': componente_options,
        'atividade_options': atividade_options,
        'subatividade_options': subatividade_options,
        'equipe_projeto_options': equipe_projeto_options,
    }


def _build_bound_state_json(bound_state):
    """Versão JSON-serializável do bound_state (sem QuerySets)."""
    if not bound_state:
        return {}
    return {k: v for k, v in bound_state.items() if not k.endswith('_options')}


def _build_bound_state_from_ids(projeto_id, componente_id, atividade_id, subatividade_id, equipe_projeto_id=None):
    """Helper compartilhado. POST: lê de form.data. GET: lê do instance.

    Retorna o shape que o template v2 espera: ids, *_options e step=1.
    """
    from ..models import Subatividade
    projeto_id = projeto_id or ''
    componente_id = componente_id or ''
    atividade_id = atividade_id or ''
    return {
        'projeto': projeto_id,
        'componente': componente_id,
        'atividade': atividade_id,
        'subatividade': subatividade_id or '',
        'subatividade_outro': '',
        'sem_controle_lista': '',
        'equipe_projeto': equipe_projeto_id or '',
        'equipe_adicional': [],
        'indicadores': {},
        'step': 1,
        'projeto_options': Projeto.objects.all(),
        'componente_options': (
            Componente.objects.filter(projeto_id=projeto_id).order_by('codigo')
            if projeto_id and str(projeto_id).isdigit() else Componente.objects.none()
        ),
        'atividade_options': (
            Atividade.objects.filter(componente_id=componente_id).order_by('codigo')
            if componente_id and str(componente_id).isdigit() else Atividade.objects.none()
        ),
        'subatividade_options': (
            Subatividade.objects.filter(atividade_id=atividade_id).order_by('id')
            if atividade_id and str(atividade_id).isdigit() else Subatividade.objects.none()
        ),
        'equipe_projeto_options': (
            EquipeProjeto.objects.filter(projeto_id=projeto_id)
            if projeto_id and str(projeto_id).isdigit() else EquipeProjeto.objects.none()
        ),
    }


def _build_bound_state_from_form(form):
    """Constrói bound_state a partir de um form bound (POST path)."""
    return _build_bound_state_from_ids(
        form.data.get('projeto'),
        form.data.get('componente'),
        form.data.get('atividade'),
        form.data.get('subatividade'),
        form.data.get('equipe_projeto'),
    )


def _build_bound_state_from_instance(registro):
    """Constrói bound_state a partir de uma instance persistida (GET edit / POST rascunho).

    T4 — A1 v2 (2026-06-10): edição de rascunho precisa reidratar selects
    dependentes. POST de rascunho também precisa (usuário fica no form,
    então selects devem aparecer com valores salvos).
    """
    state = _build_bound_state_from_ids(
        registro.projeto_id,
        registro.componente_id,
        registro.atividade_id,
        registro.subatividade_id,
        registro.equipe_projeto_id,
    )
    # D06: restaurar subatividade_outro e sem_controle_lista na edição
    if hasattr(registro, 'subatividade_outro'):
        state['subatividade_outro'] = registro.subatividade_outro or ''
        if registro.subatividade_outro:
            state['subatividade'] = 'outro'
    if hasattr(registro, 'sem_controle_lista'):
        state['sem_controle_lista'] = 'on' if registro.sem_controle_lista else ''
    if registro.pk:
        usuarios_info = []
        User = get_user_model()
        for ep in registro.equipe_adicional.select_related(
            'equipe__instituicao'
        ).all():
            membro = MembroEquipe.objects.filter(
                equipe=ep.equipe
            ).select_related('user', 'equipe__instituicao').first()
            if membro and membro.user:
                user = membro.user
                nome = user.get_full_name() or user.username
                org = ep.equipe.instituicao.sigla or ep.equipe.instituicao.nome
                cargo = ep.equipe.cargo or ''
                label = f'{nome} — {cargo} ({org})' if cargo else f'{nome} ({org})'
                usuarios_info.append({
                    'user_id': user.id,
                    'equipe_projeto_id': ep.id,
                    'label': label,
                })
        state['usuarios_adicionais_info'] = usuarios_info

        indicadores_valores = {}

        def _prefix(obj):
            if obj.indicador_financiador_id:
                return f'indicadores_fin_{obj.indicador_financiador_id}'
            if obj.indicador_id:
                return f'indicadores_{obj.indicador_id}'
            # Indicador virtual de Pessoas (issue #51): o backend injeta id=-999
            # em load_indicadores e o JS renderiza inputs `indicadores_-999_*`.
            # Restrito a Pessoas: outros tipos (Organizacoes, Area, Fundo, Planos)
            # não têm indicador virtual — se algum dia tiverem ambos FKs nulos, é
            # dado órfão e o prefixo antigo (`indicadores_None`) é mais honesto.
            if isinstance(obj, Pessoas):
                return 'indicadores_-999'
            # Ambos FKs nulos fora de Pessoas: dado órfão, mantém o prefixo legado.
            return 'indicadores_None'

        for p in Pessoas.objects.filter(atividade_registro=registro):
            prefix = _prefix(p)
            for field in (
                'total_pessoas', 'homens', 'mulheres', 'jovens',
                'pct_indigenas', 'pct_extrativistas', 'pct_quilombolas',
                'servidor_publico', 'foco',
            ):
                value = getattr(p, field)
                if value not in (None, ''):
                    indicadores_valores[f'{prefix}_{field}'] = value

        for o in Organizacoes.objects.filter(atividade_registro=registro):
            prefix = _prefix(o)
            for field in (
                'total_organizacoes', 'org_sociedade_civil', 'org_indigenas',
                'org_extrativistas', 'org_governo', 'foco',
            ):
                value = getattr(o, field)
                if value not in (None, ''):
                    indicadores_valores[f'{prefix}_{field}'] = value

        for a in Area.objects.filter(atividade_registro=registro):
            prefix = _prefix(a)
            if a.ha_restrito is not None:
                indicadores_valores[f'{prefix}_ha_restrito'] = a.ha_restrito
            tis = list(a.tis.values_list('id', flat=True))
            ucs = list(a.ucs.values_list('id', flat=True))
            pas = list(a.pas.values_list('id', flat=True))
            tucs = list(a.tucs.values_list('id', flat=True))
            if tis:
                indicadores_valores[f'{prefix}_tis'] = tis
            if ucs:
                indicadores_valores[f'{prefix}_ucs'] = ucs
            if pas:
                indicadores_valores[f'{prefix}_pas'] = pas
            if tucs:
                indicadores_valores[f'{prefix}_tucs'] = tucs

        for f in Fundo.objects.filter(atividade_registro=registro):
            prefix = _prefix(f)
            for field in ('quantidade', 'valor_total', 'tipo'):
                value = getattr(f, field)
                if value not in (None, ''):
                    indicadores_valores[f'{prefix}_{field}'] = value

        for pl in Planos.objects.filter(atividade_registro=registro):
            prefix = _prefix(pl)
            if pl.plano_id:
                indicadores_valores[f'{prefix}_plano_id'] = pl.plano_id
            if pl.situacao_nova:
                indicadores_valores[f'{prefix}_situacao_nova'] = pl.situacao_nova

        state['indicadores_valores'] = indicadores_valores
    return state
