"""Testes de regressão do indicador virtual de Pessoas (id=-999) — Issue #51.

O backend injeta um indicador virtual id=-999 (tipo 'pessoas') em
load_indicadores para toda atividade sem indicador real de pessoas.
Este arquivo trava o fluxo completo: render -> parse -> persistência -> edição.
"""
from datetime import date

from django.contrib.auth.models import User
from django.test import Client, TestCase

from ieb.models import (
    Atividade,
    AtividadeRegistro,
    Componente,
    Indicador,
    Instituicao,
    Meta,
    Organizacoes,
    Projeto,
    ProjetoIndicador,
)
from ieb.views.atividade_indicadores_process import _salvar_indicadores
from ieb.views.helpers_bound_state import _build_bound_state_from_instance


def _usuario():
    return User.objects.create_user('teste51', password='x')


def _projeto_com_atividade_sem_pessoas():
    """Projeto/componente/atividade com indicador de tipo != 'pessoas'.

    Segue os campos obrigatórios reais dos modelos (Codex review 2026-08-05):
    Instituicao(nome, sigla), Projeto(nome, nome_fant),
    Componente(projeto, nome, codigo, instituicao),
    Atividade(componente, nome, codigo, descricao),
    Indicador(nome, codigo, descricao, reporte, tipo),
    ProjetoIndicador(projeto, indicador) — exigido pelo filtro de
    `projeto_indicadores__projeto_id` em load_indicadores (ajax.py:159),
    Meta(atividade, indicador, base, meta, data).
    """
    inst = Instituicao.objects.create(nome='Inst Teste', sigla='IT')
    ind = Indicador.objects.create(
        nome='Hectares', codigo='IND-AREA', descricao='d', reporte='r',
        tipo='area',
    )
    proj = Projeto.objects.create(nome='Proj', nome_fant='Proj Fant')
    ProjetoIndicador.objects.create(projeto=proj, indicador=ind)
    comp = Componente.objects.create(
        projeto=proj, nome='Comp', codigo='C1', instituicao=inst,
    )
    atv = Atividade.objects.create(
        componente=comp, nome='Atv', codigo='A1', descricao='d',
    )
    Meta.objects.create(
        atividade=atv, indicador=ind, base=0, meta=100, data=date.today(),
    )
    return proj, comp, atv


class BoundStatePessoasVirtualTest(TestCase):
    def test_bound_state_usa_prefix_999_para_pessoas_virtual(self):
        """Pessoas com indicador_id=None (virtual -999) deve gerar chaves
        `indicadores_-999_*`, pois é assim que o JS renderiza os inputs."""
        proj, comp, atv = _projeto_com_atividade_sem_pessoas()
        u = _usuario()
        registro = AtividadeRegistro.objects.create(
            projeto=proj, componente=comp, atividade=atv, usuario=u,
            status='rascunho',
            descricao='descricao longa o suficiente para o teste passar ' * 3,
            local='X', data_inicio='2026-01-01', data_final='2026-01-02',
        )
        _salvar_indicadores(registro, {
            'projeto': str(proj.pk), 'atividade': str(atv.pk),
            'indicadores_-999_total_pessoas': '55',
            'indicadores_-999_homens': '25',
            'indicadores_-999_mulheres': '30',
        })
        state = _build_bound_state_from_instance(registro)
        valores = state['indicadores_valores']
        self.assertIn('indicadores_-999_total_pessoas', valores)
        self.assertIn('indicadores_-999_homens', valores)
        self.assertIn('indicadores_-999_mulheres', valores)
        self.assertNotIn('indicadores_None_total_pessoas', valores)
        self.assertEqual(valores['indicadores_-999_total_pessoas'], 55)

    def test_bound_state_prefix_none_para_organizacoes_orfa(self):
        """Organizacoes órfã (ambas FKs nulas — dado inválido herdado) deve
        gerar chaves `indicadores_None_*`. Caracterização do caminho órfão
        do _prefix (issue #66): -999 é exclusivo de Pessoas."""
        proj, comp, atv = _projeto_com_atividade_sem_pessoas()
        u = _usuario()
        registro = AtividadeRegistro.objects.create(
            projeto=proj, componente=comp, atividade=atv, usuario=u,
            status='rascunho',
            descricao='descricao longa o suficiente para o teste passar ' * 3,
            local='X', data_inicio='2026-01-01', data_final='2026-01-02',
        )
        Organizacoes.objects.create(
            atividade_registro=registro,
            indicador=None,
            indicador_financiador=None,
            total_organizacoes=7,
        )
        state = _build_bound_state_from_instance(registro)
        valores = state['indicadores_valores']
        self.assertIn('indicadores_None_total_organizacoes', valores)
        self.assertEqual(valores['indicadores_None_total_organizacoes'], 7)
        self.assertNotIn('indicadores_-999_total_organizacoes', valores)


class LoadIndicadoresVirtualTest(TestCase):
    def setUp(self):
        self.client = Client(HTTP_HOST='localhost')
        u = _usuario()
        self.client.force_login(u)

    def test_injeta_virtual_999_quando_nao_tem_pessoas(self):
        proj, comp, atv = _projeto_com_atividade_sem_pessoas()
        resp = self.client.get(
            f'/ieb/load_indicadores/?atividade={atv.pk}&projeto={proj.pk}'
        )
        self.assertEqual(resp.status_code, 200)
        tipos = [(i['id'], i['tipo']) for i in resp.json()]
        self.assertIn((-999, 'pessoas'), tipos)

    def test_nao_injeta_virtual_quando_ja_tem_pessoas_real(self):
        inst = Instituicao.objects.create(nome='Inst Teste', sigla='IT')
        ind_area = Indicador.objects.create(
            nome='Hectares', codigo='IND-AREA', descricao='d', reporte='r',
            tipo='area',
        )
        ind_pes = Indicador.objects.create(
            nome='Indigenas', codigo='IND-PES', descricao='d', reporte='r',
            tipo='pessoas',
        )
        proj = Projeto.objects.create(nome='Proj', nome_fant='Proj Fant')
        ProjetoIndicador.objects.create(projeto=proj, indicador=ind_area)
        ProjetoIndicador.objects.create(projeto=proj, indicador=ind_pes)
        comp = Componente.objects.create(
            projeto=proj, nome='Comp', codigo='C1', instituicao=inst,
        )
        atv = Atividade.objects.create(
            componente=comp, nome='Atv', codigo='A1', descricao='d',
        )
        Meta.objects.create(
            atividade=atv, indicador=ind_area, base=0, meta=100,
            data=date.today(),
        )
        Meta.objects.create(
            atividade=atv, indicador=ind_pes, base=0, meta=100,
            data=date.today(),
        )
        resp = self.client.get(
            f'/ieb/load_indicadores/?atividade={atv.pk}&projeto={proj.pk}'
        )
        ids = [i['id'] for i in resp.json()]
        self.assertNotIn(-999, ids)
        # o indicador real de pessoas continua lá
        self.assertIn(ind_pes.pk, ids)


class EdicaoRascunhoVirtualTest(TestCase):
    def test_editar_rascunho_mantem_valores_virtuais_no_bound_state(self):
        proj, comp, atv = _projeto_com_atividade_sem_pessoas()
        u = _usuario()
        registro = AtividadeRegistro.objects.create(
            projeto=proj, componente=comp, atividade=atv, usuario=u,
            status='rascunho',
            descricao='descricao longa o suficiente para o teste passar ' * 3,
            local='X', data_inicio='2026-01-01', data_final='2026-01-02',
        )
        _salvar_indicadores(registro, {
            'projeto': str(proj.pk), 'atividade': str(atv.pk),
            'indicadores_-999_total_pessoas': '80',
            'indicadores_-999_homens': '30',
            'indicadores_-999_mulheres': '50',
        })
        state = _build_bound_state_from_instance(registro)
        self.assertEqual(
            state['indicadores_valores']['indicadores_-999_total_pessoas'], 80
        )
        self.assertEqual(
            state['indicadores_valores']['indicadores_-999_mulheres'], 50
        )
