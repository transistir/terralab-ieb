# Re-export all public names from atividade.py and sub-modules.
# This allows `from ieb.views import X` to keep working after the refactor.
from .atividade import *  # noqa: F401, F403

# Explicit underscore-prefixed names: * imports don't catch these
from .atividade import (  # noqa: F401
    logger,
    _processar_indicadores,
)
from .atividade_config import (  # noqa: F401
    _build_indicadores_config,
    _build_indicadores_config_legado,
)
from .atividade_indicadores import (  # noqa: F401
    _salvar_indicadores,
    _build_erros_fields_pessoas,
    _criar_pessoas,
    _new_indicadores_maps,
    _parse_int,
    _parse_float,
    _create_m2m_result,
)
from .atividade_edicao import (  # noqa: F401
    _render_form_v2_para_edicao,
)
from .atividade_form import (  # noqa: F401
    _atividade_registro_process,
    _salvar_rascunho,
    _render_form_v2_para_criacao,
    _render_sem_equipe_response,
    _validar_campos_obrigatorios_finalizacao,
    _validar_usuario_pode_criar_no_projeto,
)
from .helpers import (  # noqa: F401
    _derivar_equipe_projeto_do_usuario,
    _first_error_step,
    _equipes_projeto_from_usuarios_adicionais,
    _aplicar_usuarios_adicionais,
    _salvar_anexos_atividade,
    _build_instance_from_form_data,
    _build_bound_state,
    _build_bound_state_json,
    _build_bound_state_from_ids,
    _build_bound_state_from_form,
    _build_bound_state_from_instance,
    enviar_email_notificacao,
)
from .dashboard import (  # noqa: F401
    _danida_projects_queryset,
    _classificar_percentual_meta,
    _prioridade_status_meta,
    _build_pie_chart,
)
from .entidades import *  # noqa: F401, F403
from .midia_protegida import *  # noqa: F401, F403
from .atividade_detalhe import (  # noqa: F401
    atividade_registro_acesso_view,
)
