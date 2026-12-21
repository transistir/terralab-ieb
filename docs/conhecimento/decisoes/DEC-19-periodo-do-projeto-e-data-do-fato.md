# DEC-19 — Período pertence ao Projeto; data do fato é o início da atividade

- ID: DEC-19
- Tipo: domínio
- Status: aprovada
- Data: 2026-11-13
- Aprovada por: Eduardo (gestor)
- Origem: [bloco C](../levantamento/bloco-c-conceitos.md) — C8; [bloco E](../levantamento/bloco-e-conflitos-plano.md) — E3
- Alcance: sistema
- Substitui: DEC-2
- Substituída por: —
- Impacto no plano: A5 (revisar: vigência no Projeto; A5 simplificado)
- Relacionadas: [D5](D5-metas.md), DEC-29, DEC-38

## Decisão

O período geral de execução pertence ao Projeto (vigência). O período por Meta é exceção explícita. A data do fato é o início da atividade; a data em que o registro foi feito é guardada à parte.

## Em aberto

- Controle de metas por ano (DEC-29, adiada).

## Histórico

- 2026-11-13 — aprovada no levantamento da transistir/terralab-ieb#62. Substitui DEC-2.
- 2026-11-18 — complemento (revisão do PR transistir/terralab-ieb#64; origem: [bloco L](../levantamento/bloco-l-revisao-pr64.md)): a vigência do Projeto entra na Fase 2. Uma meta sem início de apuração (`data_inicio`) conta a partir do início da vigência do Projeto; uma meta com `data_inicio` conta a partir dele. O prazo da meta (`Meta.data`) é a referência de monitoramento. Em ambos os casos, os registros dentro da vigência do Projeto e posteriores ao prazo da meta entram no realizado da meta, marcados com o aviso de entrada depois da meta. Continua valendo a E3 (bloco E): a trava contra sobreposição de período por Meta fica para o controle de metas por ano (DEC-29), e nenhuma outra trava de unicidade de metas entra nesta fase.
