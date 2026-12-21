from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth.decorators import login_required

from ..models import (
    AtividadeRegistro,
    Pessoas,
    Organizacoes,
    Area,
    AreasProtegidas,
    Evento,
    Rede,
    PequenoProjeto,
    Fundo,
    Parcerias,
    Planos,
    Produtos,
    Contratos,
    Leis,
    Mobilizados,
    AtividadeRegistroModelo,
)
from ..utils.permissoes import user_pode_ver_anexos, user_pode_ver_registro

__all__ = [
    'atividade_registro_detalhe_view',
    'atividade_registro_anterior',
    'atividade_registro_proximo',
    'atividade_registro_acesso_view',
]


@login_required
def atividade_registro_acesso_view(request, pk):
    """Issue #63 (63.2): rota de entrada do link enviado por e-mail.

    Exige login (decorador) e papel no projeto (`user_pode_ver_anexos`).
    Não serve mídia nem dados: quem pode, é redirecionado ao detalhe;
    quem não pode, leva 403. Registro excluído → 404 (manager ativo).
    """
    registro = get_object_or_404(AtividadeRegistro, pk=pk)
    if not user_pode_ver_anexos(request.user, registro):
        return HttpResponseForbidden(
            'Acesso restrito à equipe do projeto e a administradores.')
    return redirect('atividade_registro_detalhe', pk=registro.pk)


@login_required
def atividade_registro_detalhe_view(request, pk):
    atividade_registro = get_object_or_404(AtividadeRegistro, pk=pk)

    # D2 G1: verificar visibilidade por equipe
    if not user_pode_ver_registro(request.user, atividade_registro):
        return HttpResponseForbidden(
            'Você não tem permissão para visualizar este registro.'
        )

    # Issue #63 (63.1): anexos seguem a regra provisória de mídia — quem
    # não pode vê-los não recebe nem os objetos (nem os nomes de arquivo)
    # e leva um aviso, mas continua vendo o resto do registro.
    pode_ver_anexos = user_pode_ver_anexos(request.user, atividade_registro)
    fotos = atividade_registro.fotos_set.all()
    listas_presenca = atividade_registro.listas_presenca_set.all()
    return render(request, 'atividade_registro_detalhe.html', {
        'atividade_registro': atividade_registro,
        'fotos': fotos if pode_ver_anexos else fotos.none(),
        'listas_presenca': (
            listas_presenca if pode_ver_anexos else listas_presenca.none()),
        'tem_anexos_ocultos': not pode_ver_anexos and (
            fotos.exists() or listas_presenca.exists()),
        'pessoas': Pessoas.objects.filter(atividade_registro=atividade_registro),
        'organizacoes': Organizacoes.objects.filter(atividade_registro=atividade_registro),
        'area': Area.objects.filter(atividade_registro=atividade_registro),
        'areas_protegidas': AreasProtegidas.objects.filter(atividade_registro=atividade_registro),
        'eventos': Evento.objects.filter(atividade_registro=atividade_registro),
        'redes': Rede.objects.filter(atividade_registro=atividade_registro),
        'pequenos_projetos': PequenoProjeto.objects.filter(atividade_registro=atividade_registro),
        'fundos': Fundo.objects.filter(atividade_registro=atividade_registro),
        'parcerias': Parcerias.objects.filter(atividade_registro=atividade_registro).first(),
        'planos': Planos.objects.filter(atividade_registro=atividade_registro).select_related('plano'),
        'produtos': Produtos.objects.filter(atividade_registro=atividade_registro).first(),
        'contratos': Contratos.objects.filter(atividade_registro=atividade_registro).first(),
        'leis': Leis.objects.filter(atividade_registro=atividade_registro).first(),
        'mobilizados': Mobilizados.objects.filter(atividade_registro=atividade_registro).first(),
        'modelos': AtividadeRegistroModelo.objects.filter(atividade_registro=atividade_registro).select_related('modelo'),
    })


@login_required
def atividade_registro_anterior(request, pk):
    current_record = get_object_or_404(AtividadeRegistro, id=pk)
    previous_record = AtividadeRegistro.objects.filter(id__lt=current_record.id).order_by('-id').first()
    if previous_record:
        return redirect('atividade_registro_detalhe', pk=previous_record.id)
    else:
        return redirect('atividade_registro_detalhe', pk=current_record.id)


@login_required
def atividade_registro_proximo(request, pk):
    current_record = get_object_or_404(AtividadeRegistro, id=pk)
    next_record = AtividadeRegistro.objects.filter(id__gt=current_record.id).order_by('id').first()
    if next_record:
        return redirect('atividade_registro_detalhe', pk=next_record.id)
    else:
        return redirect('atividade_registro_detalhe', pk=current_record.id)
