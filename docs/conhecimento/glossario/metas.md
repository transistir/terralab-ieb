# Glossário — indicadores, metas e apuração

Formato e campos: [CONVENCOES](../CONVENCOES.md#4-glossário). Nome no código verificado em 2026-11-16.

### G-PORTFOLIO — Portfólio de indicadores

- Definição: conjunto de indicadores habilitados num projeto. Um indicador do portfólio sem meta é pendência visível, sem registro nem apuração.
- Não confundir com: G-META.
- Nome no código: `ProjetoIndicador`, `ProjetoIndicadorFin`
- Estado no sistema: existe (a pendência visível: planejado)
- Decisões: DEC-24, DEC-6
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-INDICADOR — Indicador IEB

- Definição: indicador institucional do IEB, com tipo (pessoas, área, planos…) e desagregações. A ficha declara nível, verificação, agregação e orientação.
- Não confundir com: G-INDICADOR-FINANCIADOR; G-SATELITE.
- Nome no código: `Indicador`
- Estado no sistema: existe (a ficha: planejado)
- Decisões: DEC-36, DEC-44
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-INDICADOR-FINANCIADOR — Indicador de financiador

- Definição: indicador próprio de um financiador, que pode ter um equivalente IEB.
- Não confundir com: G-INDICADOR.
- Nome no código: `IndicadorFinanciador`
- Estado no sistema: existe
- Decisões: DEC-21, DEC-27
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-EQUIVALENCIA — Equivalência

- Definição: ligação entre um indicador de financiador e um indicador IEB, que permite somar os resultados na visão IEB e mantê-los separados na visão do financiador. Deve ser dado versionável.
- Não confundir com: igualdade de definição; dois indicadores equivalentes podem ter recortes diferentes.
- Nome no código: `IndicadorFinanciador.equivalente_ieb` (FK única, não versionável)
- Estado no sistema: existe (versionamento: planejado)
- Decisões: DEC-21
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-META — Meta

- Definição: alvo de um indicador numa atividade, com linha de base, valor e período. A meta do projeto nos indicadores aditivos é a soma das metas das atividades; nos de contagem distinta e de estado, a regra está pendente.
- Não confundir com: a classe interna `class Meta` dos modelos Django, que é configuração técnica e não tem relação com metas.
- Nome no código: `Meta`, `MetaFinanciador`
- Estado no sistema: existe (versões do plano de metas: planejado)
- Decisões: [D5](../decisoes/D5-metas.md), DEC-36, DEC-37
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-PLANO-DE-METAS — Plano de metas

- Definição: conjunto versionado das metas e linhas de base do projeto: versão inicial reportada e revisões, cada uma com justificativa, autor, data e comunicação ao financiador.
- Não confundir com: G-META (um alvo); G-PLANO (plano territorial).
- Nome no código: não existe
- Estado no sistema: planejado
- Decisões: DEC-37
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-LINHA-DE-BASE — Linha de base

- Definição: ponto inicial do indicador. A ficha declara a regra de agregação (igual à da meta), a data e a fonte.
- Não confundir com: G-REALIZADO.
- Nome no código: `Meta.base`
- Estado no sistema: existe (não entra no percentual atual)
- Decisões: DEC-18, DEC-36
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-REALIZADO — Realizado

- Definição: o que foi apurado a partir dos registros. Há dois números: realizado finalizado e realizado validado; o relatório usa o validado.
- Não confundir com: G-LINHA-DE-BASE; o reportado (cópia guardada ao fechar um período).
- Nome no código: `Meta.realizado`, `MetaFinanciador.realizado`
- Estado no sistema: existe (só o finalizado; o validado: planejado)
- Decisões: DEC-3, DEC-39, DEC-38
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-PERCENTUAL — Percentual

- Definição: avanço entre a linha de base e a meta. A fórmula de cada tipo fica na ficha do indicador.
- Não confundir com: realizado ÷ meta (cálculo atual, que ignora a base).
- Nome no código: `Meta.percentual`
- Estado no sistema: existe (diverge da decisão)
- Decisões: DEC-18, DEC-36
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-PERIODO — Período (4 sentidos)

- Definição: a palavra tem quatro sentidos no projeto. **Vigência:** período geral de execução do projeto. **Período de apuração da meta:** exceção explícita por meta. **Período de reporte:** parcial ou final, com prazo, aberto ou fechado. **Recorte do relatório:** anual, total ou intervalo de meses escolhido.
- Não confundir com: G-DATA-DO-FATO.
- Nome no código: vigência não existe; `Meta.data_inicio` e `Meta.data`; período de reporte não existe
- Estado no sistema: existe (período da meta); vigência e período de reporte: planejado
- Decisões: DEC-19, DEC-29, DEC-38, DEC-28
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-VIGENCIA — Vigência

- Definição: período geral de execução do projeto. É a referência padrão de período; o período por meta é exceção explícita.
- Não confundir com: G-PERIODO-DE-REPORTE; período de apuração da meta.
- Nome no código: não existe
- Estado no sistema: planejado
- Decisões: DEC-19
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-DATA-DO-REGISTRO — Data do registro

- Definição: quando o registro foi feito (criação e finalização), guardada à parte da data do fato.
- Não confundir com: G-DATA-DO-FATO.
- Nome no código: `AtividadeRegistro.finalizado_em`; a data de criação não existe (planejada no B4)
- Estado no sistema: existe (finalização); criação: planejado
- Decisões: DEC-19
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-DATA-DO-FATO — Data do fato

- Definição: o início da atividade; define em que período o resultado entra. A data em que o registro foi feito é guardada à parte.
- Não confundir com: data do registro (criação ou finalização).
- Nome no código: `AtividadeRegistro.data_inicio`; a data de criação ainda não existe (`finalizado_em` existe)
- Estado no sistema: existe (data do fato); data do registro: planejado
- Decisões: DEC-19
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada
