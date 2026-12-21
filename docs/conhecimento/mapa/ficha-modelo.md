# Ficha de indicador — modelo

Modelo do contrato de cada métrica. As fichas em `mapa/` são a **entrega inicial da C2** (metodologia de M&A): o modelo e 3 fichas-piloto (Pessoas, Área/hectares e Planos). A C2 continua aberta, e a validação do consultor antes do C1 continua valendo ([impacto-fase2](../impacto-fase2.md)). Conteúdo mínimo: DEC-36.

## Como usar

1. Copie as seções abaixo para `mapa/<indicador>.md`.
2. Preencha cada campo com a regra aprovada (ID da decisão) ou "sem decisão". Nada é inventado.
3. Comportamento do código só entra nas colunas "código" e "teste", com `arquivo::símbolo` e a data em que foi verificado.
4. Teste existente e comportamento legado **não** confirmam uma regra.

## 1. Identificação

- **Indicador(es):** códigos IEB e de financiador cobertos.
- **Arquétipo:** aditivo (fluxo que soma), contagem distinta, estado qualitativo ou área (herdada ou de intervenção, DEC-16).
- **Nível na cadeia de resultados:** produto, resultado ou impacto (DEC-36).
- **Resultado do quadro lógico:** texto (DEC-46).
- **Verificado em:** AAAA-MM-DD.

## 2. Contrato da métrica (5 colunas por campo)

| Campo | Decisão | Código (`arquivo::símbolo`) | Teste existente | Evidência P1 | Em aberto |
|---|---|---|---|---|---|
| Definição: o que o resultado significa para a operação | | | | | |
| Unidade e granularidade: o que exatamente é contado ou somado | | | | | |
| Fonte: qual registro ou campo é autoritativo | | | | | |
| Operação: soma, contagem, distinto, último estado, cálculo espacial | | | | | |
| Linha de base e meta: regra de agregação, data e fonte da base (DEC-36) | | | | | |
| Percentual: fórmula a partir da base (DEC-18) | | | | | |
| Período: qual data do fato define a inclusão e quais limites são inclusivos (DEC-19) | | | | | |
| Data do registro: como distinguir quando ocorreu de quando foi registrado | | | | | |
| Escopo: agregação por atividade, componente e projeto (DEC-22) | | | | | |
| Duplicidade: qual chave identifica repetição e quando ela é permitida | | | | | |
| Estado: quais situações do registro entram (finalizado, validado; DEC-39) | | | | | |
| Equivalência: como IEB e financiador se relacionam (DEC-21) | | | | | |
| Meio de verificação e critério de validação do coordenador (DEC-36) | | | | | |

## 3. Caminho no código

Formulário → parse → satélite → apuração → consumidores. Uma linha por etapa, no formato `arquivo::símbolo` (a linha é complemento opcional).

## 4. Divergências entre código e decisão

Lista do que o código faz de diferente da regra aprovada, rotulada como "comportamento observado, não é regra".

## 5. Texto de orientação para a equipe

Texto curto que vai para o formulário e para o guia (fonte única; DEC-36).

## 6. Testes existentes e perguntas atendidas

Testes que cobrem o caminho e perguntas de competência (`PC-NN`) que a ficha ajuda a responder.
