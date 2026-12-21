# DEC-16 — Territórios, hectares e ações; tipos de indicador de área

- ID: DEC-16
- Tipo: domínio
- Status: aprovada
- Data: 2026-11-13
- Aprovada por: Eduardo (gestor)
- Origem: [bloco C](../levantamento/bloco-c-conceitos.md) — C4; [bloco F](../levantamento/bloco-f-revisao-plano.md) — Q2 da revisão do plano
- Alcance: sistema + proposta institucional
- Substitui: —
- Substituída por: —
- Impacto no plano: A6 (revisar: o plano mistura os dois tipos num indicador)
- Relacionadas: [D1b](D1b-hectares.md), DEC-5, DEC-36

## Decisão

Territórios, hectares e ações por território são três medidas distintas, sem dupla contagem. Há tipos de indicador de área: **área herdada** soma os hectares dos territórios relacionados (TI, UC, PA, TUC), contando cada território uma vez só, mesmo com várias atividades; **área de intervenção** soma os hectares informados de cada intervenção, que podem ser várias no mesmo território, até atingir a meta. O tipo é característica do indicador, e não do registro, e é declarado na ficha do indicador.

## Em aberto

- Outros tipos de indicador de área que surgirem.
- Ações por território discriminadas por tipo de ação (ex.: formação, expedição): estava na skill original (commit `4b46d68`); a C4 confirmou só as três medidas distintas. Detalhar na rodada de indicadores.
- Sobreposição entre áreas distintas: por enquanto, somadas integralmente (DEC-5).
- Diferença de significado entre área direta e área indireta (rodada de indicadores).

## Histórico

- 2026-11-13 — aprovada no levantamento da transistir/terralab-ieb#62.
- 2026-11-16 — orientação para a issue de área: o cálculo segue o tipo do indicador (herdada = só territórios; intervenção = só hectares informados), nunca os dois juntos (bloco K, K11). Detalhar na rodada de indicadores.
- 2026-11-18 — complemento (revisão do PR transistir/terralab-ieb#64; origem: [bloco L](../levantamento/bloco-l-revisao-pr64.md)): o tipo de área de cada indicador é marcado pelas flags que já existem em `Indicador` e `IndicadorFinanciador`, e elas se mantêm. `desag_restrito` = **área de intervenção**: hectares informados em `Area.ha_restrito`. `desag_direto` e `desag_indireto` = **área herdada**: hectares dos territórios selecionados (TI, UC, PA, TUC). Atenção ao nome: a flag "Área Direta" se refere aos territórios (herdada), e não à intervenção direta. Cada indicador usa um único modo: restrito, direto ou indireto, nunca mais de um. O cadastro do indicador deve garantir isso (item do roadmap). Uma mesma atividade pode abastecer indicadores de modos diferentes, e os números ficam separados, nunca somados. O cálculo, inclusive a apuração da Fase 2, segue o modo do indicador (bloco K, K11), e não o que estiver preenchido no registro. Na área herdada, cada território conta uma vez só ([D1b](D1b-hectares.md)); a sobreposição geográfica continua fora da fase (DEC-5). Os detalhes de cada indicador ficam para a rodada de indicadores.
- 2026-11-18 — esclarecido: cada indicador de área tem **exatamente um** modo; não há indicador de área sem modo (origem: [bloco L](../levantamento/bloco-l-revisao-pr64.md), L36).
