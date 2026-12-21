# DEC-7 — Reabrir registro que alterou plano

- ID: DEC-7
- Tipo: domínio
- Status: aprovada
- Data: 2026-11-12
- Aprovada por: Eduardo (gestor)
- Origem: fase 2, §1 "Decisões do gestor", texto literal fixado no commit `c73754b` (`docs/rev_nov26/fase2-plano.md`)
- Alcance: sistema
- Substitui: —
- Substituída por: —

## Decisão

**Reversão segura.** Se a transição do registro é a mais recente do plano: catálogo volta a `situacao_anterior` e o histórico recebe `revertida_em` (não é apagado). Se houve transição posterior de outro registro: catálogo intocado, aviso no detalhe. Refinalizar só gera histórico se a situação declarada difere da vigente. Soft-delete de finalizado pelo admin segue a mesma regra.

## Histórico

- 2026-11-12 — aprovada pelo gestor no plano da fase 2.
- 2026-11-14 — complemento: a situação do plano no catálogo passa a mudar na validação; até a validação existir, muda na finalização (bloco J, Q3; DEC-39).
