# Relações entre entidades

Uma linha por relação. As entidades são termos do [glossário](INDEX.md#glossário), e a regra de cada relação fica na decisão citada. Origem: [bloco G](levantamento/bloco-g-entidades.md), [bloco H](levantamento/bloco-h-ciclo.md) e adendo 2 (bloco J, Q15). Estado no sistema verificado em 2026-11-16.

- **Cardinalidade:** `1:N` (um para muitos), `N:N` (muitos para muitos), `0..1` (opcional, no máximo um).
- **Estado:** *existe* (no código), *planejado* (decidido, sem código), *proposta* (direção definida, desenho em aberto).

## Estrutura

| De | Relação | Para | Cardinalidade | Obrigatória? | Estado | Decisões |
|---|---|---|---|---|---|---|
| G-PROGRAMA | agrupa | G-PROJETO | N:N | não | existe | DEC-40 |
| G-PROJETO | contém | G-SUBPROJETO | 1:N | não | existe (o vínculo); planejado (agregação) | DEC-34 |
| G-PROJETO | divide-se em | G-COMPONENTE | 1:N | sim | existe | DEC-22 |
| G-COMPONENTE | agrupa | G-ATIVIDADE | 1:N | sim | existe | DEC-22, DEC-20 |
| G-ATIVIDADE | detalha-se em | G-SUBATIVIDADE | 1:N | não | existe | DEC-22 |
| G-ATIVIDADE | é executada em | G-REGISTRO | 1:N | — | existe | DEC-22 |
| G-ATIVIDADE | tem responsável | G-INSTITUICAO | N:N | sim (uma ou mais) | planejado (hoje 1 por componente) | DEC-33 |
| G-ATIVIDADE | tem recorte | G-AREA-TEMATICA | N:N | não | proposta | DEC-35 |

## Indicadores e metas

| De | Relação | Para | Cardinalidade | Obrigatória? | Estado | Decisões |
|---|---|---|---|---|---|---|
| G-PROJETO | habilita | G-PORTFOLIO | 1:N | — | existe | DEC-24 |
| G-ATIVIDADE | recebe | G-META (por indicador) | 1:N | não (sem meta = pendência) | existe | [D5](decisoes/D5-metas.md), DEC-24 |
| G-META | pertence a | G-PLANO-DE-METAS (versão) | N:1 | sim | planejado | DEC-37 |
| G-INDICADOR-FINANCIADOR | equivale a | G-INDICADOR | N:0..1 | não | existe (FK única); planejado (versionável) | DEC-21 |
| G-REGISTRO | gera | G-SATELITE (resultado) | 1:N | — | existe | DEC-6 |
| G-SATELITE | mede | G-INDICADOR ou G-INDICADOR-FINANCIADOR | hoje N:0..1 (no máximo um; constraint NAND, aceita os dois nulos); planejado: exatamente um (A3) | sim, depois do A3 | existe (no máximo um); planejado (exatamente um) | DEC-6, [D4](decisoes/D4-pessoas-virtual.md) |
| G-PROJETO | tem | G-PERIODO-DE-REPORTE | 1:N | — | planejado | DEC-38 |
| G-PERIODO-DE-REPORTE | guarda | G-REPORTADO | 1:N (por indicador) | sim, ao fechar | planejado | DEC-38 |

## Pessoas e papéis

| De | Relação | Para | Cardinalidade | Obrigatória? | Estado | Decisões |
|---|---|---|---|---|---|---|
| G-PESSOA-DA-EQUIPE | atua em | G-PROJETO | N:N | — | existe (`EquipeProjeto`) | DEC-32 |
| G-PESSOA-DA-EQUIPE | tem papel no projeto | G-ASSESSOR, G-COORDENADOR | N:N | — | planejado | DEC-40 |
| G-PESSOA-DA-EQUIPE | é usuário por | conta do sistema | 0..N (cada conta liga a no máximo uma pessoa) | não | existe (`MembroEquipe`: conta 1:1, pessoa 1:N); mudar o limite é proposta, ligação a avaliar | DEC-32 |
| G-REGISTRO | é validado por | G-COORDENADOR | N:0..1 | não (até a validação existir) | planejado | DEC-39 |
| G-REGISTRO | conta | G-PARTICIPACAO | 1:N | — | existe (total por registro) | [D1a](decisoes/D1a-pessoas.md), DEC-25 |

## Organizações

| De | Relação | Para | Cardinalidade | Obrigatória? | Estado | Decisões |
|---|---|---|---|---|---|---|
| G-ORGANIZACAO | tem papel (executora, parceira, beneficiária) em | G-PROJETO ou G-ATIVIDADE | N:N | — | proposta | DEC-33 |
| G-ORGANIZACAO | pertence a | organização-mãe | N:0..1 | não | proposta | DEC-33 |
| G-REGISTRO | envolve | G-ORGANIZACAO-ENVOLVIDA | N:N | não | planejado (escolha na lista) | DEC-17 |
| G-SUBPROJETO | é executado por | G-ORGANIZACAO (parceira) | N:1 | sim | proposta | DEC-34 |
| G-FINANCIADOR | financia | G-PROJETO | N:N | — | existe | DEC-27, [D6](decisoes/D6-financiadores.md) |

## Território e planos

| De | Relação | Para | Cardinalidade | Obrigatória? | Estado | Decisões |
|---|---|---|---|---|---|---|
| G-REGISTRO | ocorre em | G-LOCAL-DA-ATIVIDADE | 1:N | sim, para finalizar | existe (um só local, em texto) | DEC-15 |
| G-REGISTRO | alcança | G-TERRITORIO-ALCANCADO | N:N | não | planejado | DEC-15, DEC-42 |
| G-PROJETO / G-ATIVIDADE | planeja atuar em | território (ProjetoTI, AtividadeTI) | N:N | não | existe (não é evidência) | DEC-15, DEC-42 |
| G-REGISTRO | altera situação de | G-PLANO (G-TRANSICAO-DE-PLANO) | N:N | não | existe | DEC-1, DEC-7 |
| G-REGISTRO | relaciona-se com | G-PLANO (G-TIPO-DE-RELACAO) | N:N | não | planejado | DEC-1 |
