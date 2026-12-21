# DEC-18 — Percentual = avanço entre linha de base e meta

- ID: DEC-18
- Tipo: domínio
- Status: aprovada
- Data: 2026-11-13
- Aprovada por: Eduardo (gestor)
- Origem: [bloco C](../levantamento/bloco-c-conceitos.md) — C7
- Alcance: sistema + proposta institucional
- Substitui: —
- Substituída por: —
- Impacto no plano: A0 e C1 (atenção: a coluna percentual depende desta fórmula)
- Relacionadas: DEC-36

## Decisão

A linha de base é o ponto inicial e a meta é o alvo. O percentual mede o avanço entre as duas. A fórmula exata depende do tipo do indicador (incremento, acumulado, distinto, qualitativo) e fica na ficha do indicador.

## Histórico

- 2026-11-13 — aprovada no levantamento da transistir/terralab-ieb#62.
- 2026-11-16 — divergência com o código registrada em [impacto-fase2](../impacto-fase2.md#2-comportamento-observado-no-código) (bloco K, K8).
- 2026-11-18 — complemento (revisão do PR transistir/terralab-ieb#64; origem: [bloco L](../levantamento/bloco-l-revisao-pr64.md)): a linha de base entra nos cálculos, para medir o avanço real do projeto. A meta cadastrada é o **total a atingir**, o que pode variar nos indicadores qualitativos. Até a ficha de cada indicador definir a fórmula definitiva, vale para todos a **fórmula provisória** `percentual = realizado ÷ (meta − base) × 100`, em que o realizado é o executado dentro do período do projeto (DEC-19), sem somar a linha de base. No agregado entre atividades, nos indicadores aditivos ([D5](D5-metas.md)), vale `Σ realizado ÷ (Σ meta − Σ base) × 100`; o agregado dos demais tipos segue pendente ([D5](D5-metas.md)). Quando a conta não é possível (meta igual à base), o percentual aparece como 0%, o mesmo tratamento que hoje é dado à meta igual a 0. Meta menor que a base não deve acontecer, e o tratamento fica para a rodada de indicadores. No projeto atual a base é 0, e o resultado não muda, mas a regra vale desde já. Os dashboards só mostram aviso sobre o percentual se não for viável implementar este cálculo. A rodada de indicadores revisa todas essas fórmulas.
- 2026-11-18 — sai do Em aberto "se o realizado conta só entregas novas ou o acumulado com a base": definido no complemento acima (origem: [bloco L](../levantamento/bloco-l-revisao-pr64.md), L31).
