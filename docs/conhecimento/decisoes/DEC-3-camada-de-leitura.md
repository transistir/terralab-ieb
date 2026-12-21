# DEC-3 — Camada de leitura

- ID: DEC-3
- Tipo: técnica
- Status: aprovada
- Data: 2026-11-12
- Aprovada por: Eduardo (gestor)
- Origem: fase 2, §1 "Decisões do gestor", texto literal fixado no commit `c73754b` (`docs/rev_nov26/fase2-plano.md`)
- Alcance: sistema
- Substitui: —
- Substituída por: —

## Decisão

Tabela `leitura_realizado` mantida por Python (`apuracao`) + views SQL finas no schema `leitura`; papel PostgreSQL somente-leitura. API fica para a Fase 4.

## Histórico

- 2026-11-12 — aprovada pelo gestor no plano da fase 2.
- 2026-11-14 — complemento: a camada de leitura expõe dois números, realizado finalizado e realizado validado (bloco H, H-a; DEC-39).
