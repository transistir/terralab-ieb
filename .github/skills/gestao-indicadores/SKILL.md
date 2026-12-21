---
name: gestao-indicadores
description: "Use para gestão, análise, revisão, desenho ou implementação de indicadores, metas, linha de base, realizado, períodos, formulários de registro, dashboards, participantes, territórios, equivalências de financiadores e monitoramento de projetos no Terralab-IEB. Carrega a base de conhecimento por IDs e separa decisão do gestor, código e hipótese antes de alterar cálculos."
---

# Gestão de indicadores e do conhecimento do projeto

## Objetivo

Garantir que todo trabalho sobre indicadores, apuração, formulários de registro e monitoramento parta das regras aprovadas pelo gestor e do significado de negócio, e não do comportamento atual do código, de testes antigos ou de suposições.

## Quando usar

- Revisar ou desenhar indicadores, metas, linha de base, realizado, percentual ou períodos.
- Mexer em apuração, formulário de registro, satélites de resultado, dashboards ou relatórios.
- Investigar divergências entre formulário, modelos, banco, painéis e relatórios.
- Apoiar o monitoramento: olhar vivo da coordenação e fechamento de relatórios para financiadores.
- Conduzir uma rodada de elaboração do conhecimento com o gestor.

## Como carregar o contexto

Esta skill é o método. O conteúdo está em `docs/conhecimento/`.

1. Leia `docs/conhecimento/INDEX.md`: ele lista todos os arquivos e as decisões por status.
2. Identifique os IDs da tarefa: decisões (`DEC-NN`, `D<n>`), termos (`G-<SLUG>`) e perguntas (`PC-NN`).
3. Carregue só os arquivos desses IDs, mais a ficha do indicador em `docs/conhecimento/mapa/`, se houver.
4. Confira as convenções em `docs/conhecimento/CONVENCOES.md` antes de escrever na base.

**Modelo local ou cliente sem suporte a skills:** o cliente precisa fornecer este arquivo e o INDEX como contexto; o modelo não descobre arquivos sozinho. Orçamento por pacote: skill + INDEX + arquivos da tarefa somam no máximo ~8k tokens. Se passar, divida a tarefa.

## Regras de trabalho

1. **Análise é só leitura.** Identifique se o pedido é análise, plano ou implementação. Sem autorização explícita, não altere código, dados nem documentos.
2. **Verifique no repositório.** Leia o `AGENTS.md`, a branch, o diff e o código atual. Planos e relatórios envelhecem.
3. **Separe sempre:** decisão aprovada pelo gestor; comportamento observado no código; comportamento coberto por teste; evidência medida em cópia anonimizada; hipótese ou pergunta aberta.
4. **Código não prova regra.** Teste pode congelar uma regra antiga. Revisão automatizada confere código, não o significado de negócio.
5. **Fatos antes de perguntas.** O que pode ser verificado no código ou nos documentos é verificado, e não perguntado ao gestor (DEC-48).
6. **Pergunte ao gestor** toda decisão que mude contagens, percentuais, períodos, escopo ou deduplicação. Se ele ainda não souber, registre como pendência; não adote em silêncio a regra atual.
7. **Não promova hipótese a decisão.** Proposta técnica fica marcada como proposta; o que falta decidir vai para "Em aberto".
8. **Dados pessoais:** não acesse produção nem peça dados pessoais. Use só cópia autorizada e anonimizada, com consultas somente leitura e resultados agregados. A IA, inclusive a local, recebe só agregados e textos sem nomes (DEC-41).
9. **Código de domínio começa por uma rodada de perguntas.** Antes de revisar o código de uma regra de domínio, faça uma rodada com muitas perguntas ao gestor (CONVENCOES §9). A de planos é obrigatória antes do código da DEC-1.

## Procedimento de descoberta

### 1. Definir o fato medido

Para cada indicador: pergunta de negócio e definição operacional; unidade e granularidade (participação, pessoa única, atividade, território, hectare, organização, transição de plano); se é fluxo acumulável, estoque, evento ou relação; fonte autoritativa; se repetições são novas entregas ou duplicatas. Indicadores diferentes não são equivalentes só porque usam o mesmo campo ou satélite.

### 2. Rastrear o caminho ponta a ponta

1. projeto, atividade e meta que habilitam o indicador;
2. formulário, parse e criação ou atualização do satélite;
3. estado do registro (rascunho, finalizado, validado, reaberto, excluído);
4. agregações e sinais que mantêm campos derivados;
5. propriedade ou serviço que calcula realizado e percentual;
6. painéis, portal, admin, exportações e consultas que consomem o valor;
7. testes existentes, casos-limite e lacunas.

Rastreie as referências de cada símbolo; não conclua que dois consumidores compartilham a regra sem conferir os dois caminhos. Cite o código como `arquivo::símbolo`.

### 3. Registrar o contrato da métrica

Use `docs/conhecimento/mapa/ficha-modelo.md` (DEC-36): cada campo com decisão, código, teste, evidência e "em aberto". As fichas em `mapa/` são a entrega da C2 (metodologia de M&A); a C2 continua aberta e passa pela validação do consultor antes do C1. Conceitos diferentes (territórios, hectares, ações por território) são medidas distintas, com unidades e regras próprias.

### 4. Comparar intenção e implementação

Liste, por prioridade: regra aprovada e implementada; regra aprovada e divergente do código; comportamento legado sem decisão; inconsistências da amostra de dados; falta de teste; perguntas que bloqueiam uma implementação segura. Não atribua divergência a alguém sem olhar o histórico do Git. Uma amostra anonimizada descreve só o estado medido.

### 5. Separar refatoração de mudança de comportamento

A0 é refatoração só quando preserva regras aprovadas:

1. aprove com o gestor o contrato das métricas a centralizar;
2. escreva testes de caracterização do comportamento aprovado;
3. registre à parte as divergências conhecidas, com a mudança esperada e o teste;
4. tire do teste de "zero mudança" o que o gestor já rejeitou;
5. compare os resultados antes e depois e rode testes focados.

Corrigir regra, dado, status, janela de tempo ou painel é mudança de comportamento: identificada, justificada, testada e planejada, nunca efeito colateral.

## Decisões mais usadas

Leia sempre o arquivo da decisão; esta lista é só um atalho.

- Pessoas e participações: [D1a](../../../docs/conhecimento/decisoes/D1a-pessoas.md), [D4](../../../docs/conhecimento/decisoes/D4-pessoas-virtual.md), DEC-6, DEC-25.
- Área e territórios: [D1b](../../../docs/conhecimento/decisoes/D1b-hectares.md), DEC-5, DEC-15, DEC-16, DEC-42.
- Metas, base e percentual: [D5](../../../docs/conhecimento/decisoes/D5-metas.md), DEC-18, DEC-24, DEC-36, DEC-37.
- Período e reporte: DEC-19, DEC-29, DEC-38.
- Planos: [D2](../../../docs/conhecimento/decisoes/D2-planos.md), [D3](../../../docs/conhecimento/decisoes/D3-planos-e-rascunho.md), DEC-1, DEC-7.
- Ciclo, papéis e visibilidade: DEC-39, DEC-40, DEC-43; hierarquia e leitura: DEC-22, DEC-3.
- Organizações e equivalências: DEC-17, DEC-21, DEC-33.
- Relatório e dados pessoais: DEC-28, DEC-41.

## Formato da entrega de uma análise

1. escopo e fontes verificadas;
2. mapa simples de conceitos e fluxo de dados;
3. matriz das métricas: comportamento atual × regra aprovada;
4. divergências, riscos e lacunas de teste, com nível de confiança;
5. decisões já tomadas (por ID) e perguntas abertas;
6. sequência recomendada, gates e comportamento esperado;
7. confirmação do que não foi alterado.

Escreva em português direto e cite arquivos e IDs.

## Manutenção

- Decisão nova ou alterada vai para `docs/conhecimento/decisoes/`, com o Histórico datado; esta skill cita só IDs.
- Atualize glossário, relações, fichas e perguntas afetados.
- Gere o INDEX e rode o verificador: `python3 ferramentas/verificar_conhecimento.py --indice`.
- Preencha o checklist de conhecimento do PR.
- Não registre dados pessoais, credenciais, dumps nem identificadores de registros reais.
- Esta skill tem no máximo 160 linhas e não usa termos de ferramenta de um fornecedor.
