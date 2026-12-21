# Levantamento — Bloco K: revisão do adendo 2

Status: **respostas do gestor, 16/11/2026**. Issue transistir/terralab-ieb#62.

**Origem:** uma IA externa fez uma revisão crítica do rascunho do adendo 2. O assistente conferiu cada achado no repositório (blocos C, F, G, H, I, J, issue #63, PR #1 e código), sem alterar arquivos e sem acessar produção. Os achados viraram perguntas K1–K15. A resposta "sim" aceita a recomendação do assistente. O texto em itálico é contexto do assistente, não resposta do gestor.

**Rótulos:** Kn = este bloco. Qn = bloco J. Gn = bloco G. F-Gn = achados da revisão do plano no bloco F.

## Já definido pelo gestor ao pedir a revisão

- **D5:** a regra de agregação dos indicadores de contagem distinta e de estado fica para a rodada de indicadores. Essa rodada é crucial, porque as regras dos indicadores vão nortear as relações e as comprovações das atividades. A meta continua cadastrada por atividade.
- **DEC-47:** aprovado manter a base em Markdown e sem RAG nesta fase. O gatilho de cerca de 300 arquivos e o `conhecimento.json` **não** foram aprovados como decisões.
- **PR #1:** o merge espera o teste ponta a ponta em cópia controlada anonimizada, e "Create a merge commit" continua adequado (ver K1).

## Rodada 1

| # | Tema | Resposta do gestor |
|---|---|---|
| K1 | *A descrição do PR #1 dizia que o teste ponta a ponta faltava, mas `docs/rev_nov26/fase2-plano.md` (commit `234c509`, no próprio PR) registra o gate P0/P1 como executado em 13/11/2026.* O gate foi cumprido, e só a descrição está desatualizada | Sim |
| K2 | Na transição (Q31), o e-mail digitado recebe só o aviso com link protegido, a mesma regra de qualquer destinatário que não seja o e-mail da conta | Sim |
| K3 | Organizações sem login deixam de receber o PDF como ficha (H17). Um PDF institucional seguro, sem lista e sem nomes, fica como questão aberta para a rodada de organizações | Sim |
| K4 | Redações de D5 (agregação pendente), DEC-36 (estrutura aprovada × conteúdo pendente), DEC-42 (só território alcançado com vínculo explícito conta como realizado, C3) e DEC-47 (Markdown e sem RAG aprovados; o resto é proposta) | Sim |
| K6 | A T2b lista os seis commits do levantamento, mais o do bloco K e o da URL do adendo, com o critério "diff vazio no levantamento". O adendo ganha a convenção de rótulos (Gn × F-Gn) | Sim |
| K7 | Comportamentos observados no código entram no adendo como "não é regra aprovada", ligados às fichas-piloto e à T9 | Sim, com as correções da rodada 2 |

## Rodada 2

| # | Tema | Resposta do gestor |
|---|---|---|
| K5 | *O gatilho de cerca de 300 arquivos era uma estimativa do assistente para reavaliar o RAG, e o `conhecimento.json` seria uma cópia derivada do Markdown em formato de nós e arestas.* Os dois ficam como propostas, o gatilho sem número fixo, e o `conhecimento.json` sai da T5 | Sim |
| K8 | O gestor lembrou que a base já conta no percentual. *Conferido: a C7 está confirmada, e o código usa `realizado / meta`.* Registrar como divergência entre o código e a C7. Se o realizado conta só entregas novas ou o acumulado com a base fica na ficha de cada indicador | Sim |
| K9 | O gestor apontou que todo registro precisa ter `data_inicio`. *Conferido: o registro já exige `data_inicio` para finalizar. O campo opcional é o `data_inicio` da Meta, e sem ele contam todos os registros, inclusive os posteriores ao prazo.* Proposta inicial: uma meta sem início conta desde o início do projeto, com o fim limitado ao prazo, a definir na DEC-38 e na rodada de indicadores | Sim |
| K10 | Para indicadores de eventos, vale o total de eventos, e os participantes vêm da desagregação. *Conferido: o código já faz isso, mas há duas fontes de participantes (`Evento.participantes` e a ficha de Pessoas).* Sai dos riscos e vira questão da rodada eventos × pessoas | Sim, **revisar na rodada de indicadores** |
| K11 | Área: calcular pelo tipo do indicador (C4), sem somar nem substituir. Orientação para a issue de área (F-G6) | Sim, **a ser detalhada e revisada na rodada de indicadores** |

## Rodada 3

| # | Tema | Resposta do gestor |
|---|---|---|
| K12 | Registrar esta revisão como bloco K | Sim |
| K13 | Corrigir na #63 o critério de e-mail (K2) e o "Fora de escopo" (K3), com o texto mostrado antes da edição | Sim |
| K14 | Atualizar a descrição do PR #1 (K1), com o texto mostrado antes da edição | Sim |
| K15 | Ordem: corrigir o rascunho e o bloco K com commit; mostrar o resumo e os textos; editar a #63 e o PR #1 e publicar o adendo, só com aprovação; registrar as URLs, commit e apagar o rascunho (DEC-30) | Sim |

## Rodada 4 (revisão do PR-A, 16/11/2026)

| # | Tema | Resposta do gestor |
|---|---|---|
| K16 | *A revisão independente do PR-A apontou que três práticas usadas nas rodadas estavam no `CONVENCOES.md` sem aprovação.* Elas passam a ser **regra**: (a) nos levantamentos, o contexto do assistente vai em itálico; (b) as perguntas da rodada são numeradas, com contexto curto e a recomendação do assistente, escritas para que "sim" aceite a recomendação; (c) o que pode ser verificado no código ou nos documentos é verificado pelo assistente, e não perguntado. Vira decisão de processo no PR-B (T8) | "Pode definir como regra esses 3 pontos" |

## Publicação (16/11/2026)

- **Adendo 2**, aprovado e publicado na #62: https://github.com/transistir/terralab-ieb/issues/62#issuecomment-6917518693
- **PR #1:** descrição atualizada (K14): https://github.com/epassarojr/terralab-ieb/pull/1
- **#63 (K13):** a conta de desenvolvimento não tem permissão para editar o corpo da issue no transistir. A correção foi publicada como comentário, que prevalece sobre o corpo até alguém com permissão aplicá-la: https://github.com/transistir/terralab-ieb/issues/63#issuecomment-6917572195
