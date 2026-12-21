# Impacto das decisões no plano da Fase 2

Este arquivo cruza cada item do plano da Fase 2 (`docs/rev_nov26/fase2-plano.md`) com as decisões que o afetam. É a **fonte única** dessa tabela: o plano da Fase 2 recebe só um link e um aviso nos itens afetados. A regra de cada decisão fica no arquivo dela, em `decisoes/`, e não é repetida aqui.

- **Origem:** levantamento da issue transistir/terralab-ieb#62 ([bloco E](levantamento/bloco-e-conflitos-plano.md), [bloco J](levantamento/bloco-j-rodadas-decisao.md), [bloco K](levantamento/bloco-k-revisao-adendo-2.md)), plano aprovado e adendos 1 e 2 (comentários na issue).
- **Issue futura:** número do item na seção 8 do plano da #62, ou o nome da issue listada no adendo 2. As issues só são abertas depois do PR-C.
- **Encaminhamento:** *revisar* (o item muda antes de virar código), *manter*, *adiar* ou *atenção* (o item segue, mas há um efeito a observar).

## 1. Itens do plano

| Item | Hoje no plano | Decisão | Encaminhamento | Quem decidiu | Issue futura |
|---|---|---|---|---|---|
| B1 | FK única registro → TI | DEC-15 | **Revisar:** locais da atividade (vários); território alcançado adiado | Eduardo (gestor), 2026-11-13, E1 | 1 |
| B2 | Coerência validada no `clean()` do registro | DEC-22 | **Revisar:** B2a (cadeia conferida na finalização) + B2b (leitura da hierarquia a partir da atividade) + rotina de correção; formulário inalterado | Eduardo (gestor), 2026-11-13, E2 | 2 |
| A0 | Módulo único de apuração, zero mudança de comportamento | DEC-18, DEC-19 | **Atenção:** o "zero mudança" congela o percentual sem base e o período sem filtro, que as decisões rejeitam. A0 continua refatoração pura; a correção vai para as issues 3 e 4 | Eduardo (gestor), 2026-11-13, C7 e C8 | 3, 4 |
| A1 | Catálogo de planos muda na finalização | [D3](decisoes/D3-planos-e-rascunho.md), DEC-7, DEC-39 | **Revisar quando a validação existir:** o catálogo passa a mudar na validação; até lá, na finalização | Eduardo (gestor), 2026-11-14, Q3 | ciclo de validação (adendo 2) |
| A3 | Indicador real de participantes (IEB-PART) | DEC-6, DEC-25 | **Manter** o A3. Os participantes de eventos (`Evento.participantes`) vão para issue própria, depois do desenho do preenchimento | Eduardo (gestor), 2026-11-13, E4 | 5 |
| A4 | Dashboards e portal com regra única (registros filtrados pelo `projeto_id` gravado) | DEC-22, DEC-40 | **Revisar:** a hierarquia é lida a partir da atividade (B2b); a visibilidade passa a ser por papel em cada projeto | Eduardo (gestor), 2026-11-13 (E2) e 2026-11-14 (H13) | 2; papéis por projeto (adendo 2) |
| A5 / DEC-2 | `ExclusionConstraint` de período por Meta; `data_inicio` opcional | DEC-19, DEC-29 | **Revisar:** vigência no Projeto e A5 simplificado; a trava de sobreposição por Meta fica adiada para o controle anual | Eduardo (gestor), 2026-11-13, E3 | 3 |
| A6 | Territórios distintos + soma de `ha_restrito` num mesmo indicador | DEC-16, [D1b](decisoes/D1b-hectares.md) | **Revisar:** o A6 mistura os dois tipos de área num indicador, e a DEC-16 separa os tipos por indicador. O cálculo segue o tipo do indicador. Detalhe na ficha `mapa/area-hectares.md` (PR-C) | Eduardo (gestor), 2026-11-13 (C4, F-G6) e 2026-11-16 (K11) | 13 |
| B4 | Carimbos e trilha de status | DEC-39 | **Revisar:** a auditoria passa a registrar o que mudou em cada campo, e o autor é avisado quando o coordenador altera o registro | Eduardo (gestor), 2026-11-14, H-c | ciclo de validação (adendo 2) |
| C1 | Coluna `percentual` em `leitura_realizado` | DEC-18 | **Atenção:** o percentual depende da fórmula da DEC-18 | Eduardo (gestor), 2026-11-13, C7 | 4 |
| DEC-3 | Camada de leitura com um realizado | DEC-3, DEC-39 | **Revisar:** a camada expõe dois números, realizado finalizado e realizado validado | Eduardo (gestor), 2026-11-14, H-a | ciclo de validação (adendo 2) |
| C2 | `metodologia-ma.md`, validada pelo consultor antes do C1 | DEC-36 | **Revisar:** a C2 passa a ser o conjunto de fichas em `mapa/`. O PR-C entrega o modelo e 3 fichas-piloto; a C2 continua aberta, e o gate do C1 e a validação do consultor continuam valendo | Eduardo (gestor), 2026-11-13, F-G4 | 8 |
| DEC-5 | Sobreposição TI/UC fora desta fase | DEC-5 | **Manter** o adiamento. Por enquanto, áreas distintas que se sobrepõem são somadas integralmente | Eduardo (gestor), 2026-11-13, E6 e F-G8 | 15 |
| DEC-6 | IEB-PART sem Meta | DEC-6, DEC-24 | **Manter**, com a exceção explícita à regra do portfólio sem Meta | Eduardo (gestor), 2026-11-13, E5 | 11 |
| [D11](decisoes/D11-organizacoes.md) | Cadastro único de organizações fora do plano | [D11](decisoes/D11-organizacoes.md), DEC-17, DEC-33 | Métrica decidida (DEC-17); cadastro único com direção definida (DEC-33), ainda fora do plano da Fase 2 | Eduardo (gestor), 2026-11-13 (C5) e 2026-11-14 (G6) | 9 |

## 2. Comportamento observado no código

Não é regra aprovada. São divergências entre o código e as decisões, verificadas em 2026-11-16 e encaminhadas para a rodada de indicadores ([bloco K](levantamento/bloco-k-revisao-adendo-2.md), K8 a K11). O caminho no código fica nas fichas do `mapa/` (PR-C).

| Observado | Item | Decisão | Encaminhamento |
|---|---|---|---|
| O percentual é realizado ÷ meta e ignora a linha de base | A0, C1 | DEC-18 | Fórmula na ficha (DEC-36) |
| Sem `data_inicio` na Meta, contam todos os registros finalizados da atividade, inclusive os posteriores ao prazo | A5 | DEC-19, DEC-38 | Proposta inicial na DEC-38 |
| Há duas fontes de participantes no mesmo registro: `Evento.participantes` e a ficha de Pessoas | A3 | DEC-25 | Rodada eventos × pessoas |
| Área: a criação do registro soma `ha_restrito` com os territórios, e o recálculo substitui a soma pelo `ha_restrito` | A6 | DEC-16 | Issue 13: calcular pelo tipo do indicador |
