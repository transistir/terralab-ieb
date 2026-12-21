# Perguntas de competência

Perguntas que o sistema e a base de conhecimento precisam responder. Se uma delas não tem resposta, falta algo no modelo, nos dados ou no conhecimento. As PC-01 a PC-08 foram validadas pelo gestor em 2026-11-13 ([bloco B](../levantamento/bloco-b-perguntas.md)). As PC-09 a PC-12 vêm do adendo 2 e ficam `a confirmar`.

- **Modo:** *olhar vivo* (acompanhamento da coordenação) ou *fechamento* (apoio ao relatório; DEC-28).
- **Recortes do fechamento:** anual, total do projeto ou intervalo de meses (DEC-28).
- **Responde hoje?** sim, parcial ou não, com a evidência verificada no código em 2026-11-16 (`views/dashboard_monitoramento.py`, `views/ajax.py`).

## PC-01 — Quanto da meta de cada indicador já foi realizado no projeto, por componente e por atividade?

- Modo: olhar vivo. Status: validada.
- Conceitos: G-META, G-REALIZADO, G-PERCENTUAL, G-COMPONENTE, G-ATIVIDADE.
- Decisões: [D5](../decisoes/D5-metas.md), DEC-18, DEC-22, DEC-3, DEC-39.
- Responde hoje? **Parcial.** `monitoramento_metas_view` lista meta, realizado e percentual por meta (atividade), com filtro de projeto. Não agrega por componente nem por projeto, e o percentual ignora a base.
- Pendências: agregação por nível (A5); fórmula do percentual; dois números, finalizado e validado.

## PC-02 — Que registros estão pendentes e que atividades estão sem registro antes do relatório?

- Modo: olhar vivo. Status: validada; texto reescrito conforme a DEC-43 (bloco H, H-b).
- Referências do alerta: (a) agora, rascunho não finalizado 10 dias depois da data de encerramento informada no registro; (b) quando houver períodos de reporte, atividades do plano sem registro no período, 30 dias antes do prazo do relatório; (c) no futuro, atividade com data planejada e sem registro.
- Conceitos: G-RASCUNHO, G-PERIODO-DE-REPORTE, G-ATIVIDADE.
- Decisões: DEC-43, DEC-38.
- Responde hoje? **Parcial.** `meus_rascunhos_view` lista os rascunhos da equipe do usuário (o admin vê também os de outros), sem o critério de 10 dias. Atividades sem registro não são detectadas.
- Pendências: alerta (a); períodos de reporte para (b); cronograma para (c).

## PC-03 — Que indicadores do projeto ainda não têm meta definida?

- Modo: olhar vivo. Status: validada.
- Conceitos: G-PORTFOLIO, G-META.
- Decisões: DEC-24, DEC-6.
- Responde hoje? **Não.** `load_indicadores` só mostra indicadores com meta na atividade; não há visão de pendências.
- Pendências: pendência visível (issue futura 11).

## PC-04 — Em quais TIs/UCs o projeto já atuou, e com quantas participações em cada uma?

- Modo: olhar vivo. Status: validada.
- Conceitos: G-TERRITORIO-ALCANCADO, G-LOCAL-DA-ATIVIDADE, G-PARTICIPACAO.
- Decisões: DEC-15, DEC-42, [D1a](../decisoes/D1a-pessoas.md).
- Responde hoje? **Parcial.** O `local` é texto (P1: 26 registros casam com uma TI); os satélites de área ligam territórios ao resultado. Não há cruzamento de participações por território.
- Pendências: locais da atividade e território alcançado (B1, DEC-15).

## PC-05 — Qual é o realizado de cada indicador do financiador no período, considerando as equivalências com os indicadores IEB?

- Modo: fechamento. Status: validada.
- Conceitos: G-INDICADOR-FINANCIADOR, G-EQUIVALENCIA, G-PERIODO.
- Decisões: DEC-21, DEC-28, DEC-38.
- Responde hoje? **Parcial.** `monitoramento_metas_view` mostra metas de financiador; a visão IEB soma equivalentes em `Meta.realizado`, exceto planos. Não há recorte por período de reporte. P1: 0 indicadores de financiador na cópia.
- Pendências: período de reporte e cópia do reportado (DEC-38); equivalências versionáveis.

## PC-06 — Que atividades aconteceram no período, com data, local, participantes e resultados?

- Modo: fechamento. Status: validada.
- Conceitos: G-REGISTRO, G-DATA-DO-FATO, G-PARTICIPACAO, G-SATELITE.
- Decisões: DEC-19, DEC-28.
- Responde hoje? **Parcial.** `monitoramento_registros_view` filtra registros por programa, projeto, atividade, status e intervalo de datas. Participantes e resultados ficam no detalhe de cada registro, sem relatório consolidado.
- Pendências: modelo de relatório (issue futura 7).

## PC-07 — Que destaques qualitativos foram registrados e a que resultado ou indicador estão ligados?

- Modo: fechamento. Status: validada; as relações ainda precisam ser elaboradas.
- Conceitos: G-REGISTRO ([dicionário do registro](../mapa/registro-dicionario.md)).
- Decisões: DEC-28.
- Responde hoje? **Não.** Os campos qualitativos (`desafios`, `propostas`, `sucesso`, `melhores_praticas`, `comentarios`) existem, sem ligação com resultado ou indicador.
- Pendências: rodada do qualitativo (issue futura 6).

## PC-08 — Que dados do período estão incompletos e precisam ser corrigidos antes do fechamento?

- Modo: fechamento. Status: validada.
- Conceitos: G-RASCUNHO, G-PORTFOLIO, G-PERIODO-DE-REPORTE.
- Decisões: DEC-43, DEC-24, DEC-38.
- Responde hoje? **Não.** Há só a lista de rascunhos da equipe do usuário.
- Pendências: critérios de incompletude no modelo de relatório.

## PC-09 — O que foi reportado no período X e o que mudou depois?

- Modo: fechamento. Status: a confirmar (adendo 2).
- Conceitos: G-REPORTADO, G-PERIODO-DE-REPORTE.
- Decisões: DEC-38, DEC-20.
- Responde hoje? **Não.** Não há período de reporte nem cópia do reportado.

## PC-10 — Que registros aguardam validação?

- Modo: olhar vivo. Status: a confirmar (adendo 2).
- Conceitos: G-FINALIZADO, G-VALIDADO, G-COORDENADOR.
- Decisões: DEC-39.
- Responde hoje? **Não.** A validação não existe.

## PC-11 — Qual é o realizado por organização executora?

- Modo: olhar vivo e fechamento. Status: a confirmar (adendo 2).
- Conceitos: G-ORGANIZACAO, G-INSTITUICAO, G-SUBPROJETO.
- Decisões: DEC-33, DEC-34.
- Responde hoje? **Não.** A instituição está no componente e não há cadastro único.

## PC-12 — Qual é o realizado por eixo temático?

- Modo: olhar vivo e fechamento. Status: a confirmar (adendo 2).
- Conceitos: G-EIXO-TEMATICO.
- Decisões: DEC-35.
- Responde hoje? **Parcial.** O "foco" é coletado em alguns satélites (`tem_foco`), sem visão agregada.
