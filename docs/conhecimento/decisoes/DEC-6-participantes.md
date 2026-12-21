# DEC-6 — Participantes

- ID: DEC-6
- Tipo: domínio
- Status: aprovada
- Data: 2026-11-12
- Aprovada por: Eduardo (gestor)
- Origem: fase 2, §1 "Decisões do gestor", texto literal fixado no commit `c73754b` (`docs/rev_nov26/fase2-plano.md`)
- Alcance: sistema
- Substitui: —
- Substituída por: —

## Decisão

Coexistem: `IEB-PART` (participantes de toda atividade) e indicadores específicos do tipo pessoas. `UniqueConstraint(Indicador.codigo)` após dedup; `has_delete_permission=False` para `IEB-PART`; injetado à parte em `load_indicadores`, não recebe `Meta`.

## Histórico

- 2026-11-12 — aprovada pelo gestor no plano da fase 2.
- 2026-11-13 — complemento: o IEB-PART é exceção explícita à DEC-24 (bloco E, E5).
