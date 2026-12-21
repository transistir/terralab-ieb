# Glossário — ciclo do registro e do reporte

Formato e campos: [CONVENCOES](../CONVENCOES.md#4-glossário). Nome no código verificado em 2026-11-16.

### G-RASCUNHO — Rascunho

- Definição: registro em preenchimento, salvo sem validação. Não conta no realizado.
- Não confundir com: G-FINALIZADO.
- Nome no código: `AtividadeRegistro.STATUS_RASCUNHO`
- Estado no sistema: existe
- Decisões: DEC-9, [D3](../decisoes/D3-planos-e-rascunho.md)
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-FINALIZADO — Finalizado

- Definição: registro concluído pelo assessor. Conta no realizado finalizado (olhar vivo). O autor pode reabrir enquanto não for validado.
- Não confundir com: G-VALIDADO.
- Nome no código: `AtividadeRegistro.STATUS_FINALIZADO`, `finalizado_em`
- Estado no sistema: existe
- Decisões: DEC-39, DEC-3
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-VALIDADO — Validado

- Definição: registro revisado e validado pelo coordenador, que pode alterá-lo com auditoria. Conta no realizado validado, usado no relatório. Só o coordenador ou a equipe de M&A reabre, com justificativa.
- Não confundir com: G-FINALIZADO.
- Nome no código: não existe
- Estado no sistema: planejado
- Decisões: DEC-39, DEC-3
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-PERIODO-DE-REPORTE — Período de reporte

- Definição: período parcial ou final de um projeto (financiador opcional), com início, fim, prazo e situação aberto ou fechado. Ao fechar, guarda-se uma cópia só-leitura do reportado.
- Não confundir com: os outros sentidos de período (G-PERIODO).
- Nome no código: não existe
- Estado no sistema: planejado
- Decisões: DEC-38, DEC-27
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-REPORTADO — Reportado

- Definição: cópia só-leitura do realizado no fechamento de um período. Mudanças posteriores aparecem como "ajuste após o relatório", com motivo.
- Não confundir com: G-REALIZADO (que pode mudar depois).
- Nome no código: não existe
- Estado no sistema: planejado
- Decisões: DEC-38, DEC-20
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada
