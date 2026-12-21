# Levantamento — Bloco F: revisão e aprovação do plano da #62

Status: **registro de origem** (issue #62). Respostas do gestor em 13/11/2026.
Este arquivo guarda a procedência das respostas dadas durante a revisão do plano. Pela DEC-30, o plano em si vive como comentário na issue, e não no repositório.

**Plano aprovado:** comentário na issue #62 — https://github.com/transistir/terralab-ieb/issues/62#issuecomment-6865920097
**Adendo 1 (repositórios):** https://github.com/transistir/terralab-ieb/issues/62#issuecomment-6875715655
**Adendo 2 (adensamento, Q1–Q31, revisão K):** https://github.com/transistir/terralab-ieb/issues/62#issuecomment-6917518693

## Decisões sobre a forma do plano

| # | Pergunta | Resposta do gestor |
|---|---|---|
| Q1 | Quais são os indicadores-piloto? | Pessoas, Área/hectares e Planos. Depois virá uma rodada de aprofundamento para cada tipo de indicador. |
| Q2 | Como funciona a área no A6? | Há **tipos diferentes de indicador de área**. Uns somam os atributos (ha) dos elementos relacionados (área herdada). Outros pedem que se informe o ha da intervenção, que se soma aos demais da atividade até atingir a meta (área de intervenção). |
| Q3 | Incluir CI do verificador? | Coberta por R3. |
| Q4 | Qual o destino dos PRs? | O gestor pediu uma avaliação. Resultado: os PRs da #62 vão contra o fork, e a promoção ao `transistir` é feita num PR único. |
| Q5 | Há outras equipes trabalhando no `transistir`? | No momento, não. Em breve outras pessoas vão trabalhar no código, **a partir desta revisão**. |
| R1 | Dividir a #62 em 3 PRs (A, B e C)? | Sim. |
| R2 | Referenciar o código por `arquivo::símbolo`? | Sim. |
| R3 | Incluir a T18 (CI do verificador)? | Sim. |
| R4 | DEC-24 (portfólio sem Meta) entra como `aprovada`? | Sim. |
| — | Planos ficam em issue ou em arquivo local? | Na issue (origem da DEC-30). |

## Revisão independente do plano (achados G1–G9)

| # | Tema | Resposta do gestor |
|---|---|---|
| G1, G2, G3, G7, G9 | Questões técnicas: CI estrito com isenções por diretório; T15 no PR-C; cherry-pick seletivo dos commits existentes; symlink com validação empírica e plano B; regra `D<n>` só para arquivos novos | "Técnicas ok" |
| G4 | A #62 entrega o início da C2 (modelo + 3 fichas); a C2 continua aberta; a validação do consultor continua antes do C1 | Sim |
| G5 | DEC-30 `a confirmar` até a aprovação final; origem na URL; não retroativa | Confirmado ("teríamos uma lógica de produção melhor"). Aprovada com o plano |
| G6 | Divergência de cálculo de área (criação soma, recálculo substitui) | **Issue própria** para tratar os cálculos de área **e** a conceituação dos diferentes tipos de indicador de área |
| G8 | D1b × DEC-5 (sobreposição) | **Pode fazer dupla contagem de áreas listadas, mesmo que se sobreponham**, por enquanto. Registrar como questão futura |

## Continuidade

| # | Tema | Resposta do gestor |
|---|---|---|
| — | Rodadas de elaboração | O gestor pediu **novas rodadas de elaboração de conceitos e relações** para a arquitetura do conhecimento. |
| Q6 | Quando fazer as rodadas? | Opção (a): começar depois do merge do PR-A. |
| Q7 | Apuração de planos: bug próprio ou dentro da DEC-1? | Dentro da DEC-1, mas **perguntando bastante** antes, para que o gestor dê o contexto certo e a revisão do código reflita a realidade da gestão dos projetos. |

## Aprovação final

| Passo | Resposta |
|---|---|
| 1. Publicar o plano na #62 (a DEC-30 passa a `aprovada`) | ok |
| 2. Apagar o rascunho local | ok |
| 3. Aguardar o merge da #60 e começar o PR-A | ok |

O gestor pediu também: "registrar tudo na documentação".

## Repositórios e issues (14/11/2026)

| # | Pergunta | Resposta do gestor |
|---|---|---|
| RP1 | Issues ficam no `transistir` ou no fork? | Ficam no `transistir` ("ok"). Código e PRs de trabalho ficam no fork. |
| RP2 | Qual é o repositório oficial? | O **desenvolvimento** acontece no `epassarojr` e no `transistir`. O **consolidado** é o `iieb`. |

**Consequências registradas** (viram a DEC-31, de processo, na T8):

- **Fluxo:** `epassarojr/terralab-ieb` (desenvolvimento, PRs de feature contra `epassarojr:develop`) → `transistir/terralab-ieb` (desenvolvimento em equipe, issues e planos) → `iieb/terralab-ieb` (consolidado). A promoção a cada nível é decidida pelo gestor.
- **Referência a issue em PR do fork:** sempre por extenso, `transistir/terralab-ieb#N`. "Closes #N" num PR do fork aponta para o próprio fork.
- **Fechamento da issue:** o fechamento automático não funciona entre repositórios sem permissão de escrita no `transistir`. A issue é fechada à mão depois do merge, ou pelo PR de promoção ao `transistir`.
- **Fato:** o fork foi criado a partir de `iieb/terralab-ieb` (campo `parent` do GitHub), e `iieb/main` está atrás de `transistir/main`. Promover ao `iieb` fica fora do escopo da #62.

> **Atualização em 2026-11-18:** a DEC-31 recebeu um complemento, na revisão do PR transistir/terralab-ieb#64: o `transistir/terralab-ieb` consolida antes do `iieb/terralab-ieb`; o `epassarojr/terralab-ieb` chega ao `transistir` por PR de tamanho decidido caso a caso; código e PRs de trabalho podem ficar nos dois repositórios; e não há obrigação de enviar PRs do `transistir` ao `epassarojr`. A frase da RP1 "Código e PRs de trabalho ficam no fork" foi ampliada por esse complemento. As respostas acima continuam como registro de origem.
