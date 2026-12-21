# DEC-2 — Meta.data_inicio

- ID: DEC-2
- Tipo: domínio
- Status: substituída
- Data: 2026-11-12
- Aprovada por: Eduardo (gestor)
- Origem: fase 2, §1 "Decisões do gestor", texto literal fixado no commit `c73754b` (`docs/rev_nov26/fase2-plano.md`)
- Alcance: sistema
- Substitui: —
- Substituída por: DEC-19

## Decisão

Permanece opcional; nenhum dado é alterado. Metas sem `data_inicio` contam até `data`. Sobreposição impedida por `ExclusionConstraint` sobre `daterange(coalesce(data_inicio,'-infinity'), data, '[]')`.

## Histórico

- 2026-11-12 — aprovada pelo gestor no plano da fase 2.
- 2026-11-13 — substituída pela DEC-19 no levantamento da transistir/terralab-ieb#62.
