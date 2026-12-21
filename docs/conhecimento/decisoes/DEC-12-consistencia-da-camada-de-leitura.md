# DEC-12 — Consistência da camada de leitura

- ID: DEC-12
- Tipo: técnica
- Status: aprovada
- Data: 2026-11-13
- Aprovada por: Eduardo (gestor)
- Origem: fase 2, §1 "Decisões complementares", texto literal fixado no commit `c73754b` (`docs/rev_nov26/fase2-plano.md`)
- Alcance: sistema
- Substitui: —
- Substituída por: —

## Decisão

Escritas que afetam a apuração passam pelos serviços de domínio; executar recálculo idempotente após as transições e reconciliação periódica para detectar/corrigir divergências.

## Histórico

- 2026-11-13 — aprovada pelo gestor no plano da fase 2.
