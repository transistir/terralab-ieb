# DEC-11 — Exclusão de catálogo

- ID: DEC-11
- Tipo: técnica
- Status: aprovada
- Data: 2026-11-13
- Aprovada por: Eduardo (gestor)
- Origem: fase 2, §1 "Decisões complementares", texto literal fixado no commit `c73754b` (`docs/rev_nov26/fase2-plano.md`)
- Alcance: sistema
- Substitui: —
- Substituída por: —

## Decisão

`PROTECT` bloqueia a exclusão física de Projeto, Componente, Atividade, Equipe ou EquipeProjeto enquanto houver qualquer registro relacionado, inclusive soft-deleted. A alternativa operacional é desativar/arquivar. É mais restritivo que o critério 8 atual da issue #60; alinhar esse critério antes de implementar B3.

## Histórico

- 2026-11-13 — aprovada pelo gestor no plano da fase 2.
