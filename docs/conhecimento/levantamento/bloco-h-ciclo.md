# Levantamento — Bloco H: ciclo do monitoramento

Status: **respostas do gestor, 14/11/2026** (issue #62, rodada de adensamento). As perguntas de acompanhamento estão no fim.

## Como o código funciona hoje (verificado em 14/11/2026)

- **Ciclo:** rascunho → finalizado. Quem cria o registro é quem finaliza, e não há etapa de revisão. O registro finalizado já conta no realizado.
- **Papéis:** só *autor* e *admin* (`is_staff`/`is_superuser`), conforme `utils/permissoes.py`. Não há coordenador.
- **Reabrir:** autor ou admin. **Descartar rascunho:** só o autor.
- **Visibilidade:** um registro finalizado é visível a **qualquer usuário logado**, de qualquer projeto (`user_pode_ver_registro`). Um rascunho é visível ao autor, à equipe e ao admin.
- **Notificação:** ao finalizar, o sistema envia um e-mail com PDF para o "e-mail de notificação" informado no registro (`views/helpers_notificacao.py::enviar_email_notificacao`).

## Respostas do gestor

**H11. Revisão**
- É desejável que um papel de **coordenador** possa **revisar e validar** os registros e, eventualmente, **alterá-los**.

**H12. Papéis desejados**

| Papel | Descrição | Escopo |
|---|---|---|
| **Assessor** | O nome passa a ser este, no lugar de "técnico de campo". Registra as atividades | projeto(s) em que atua |
| **Coordenador de projeto** | Pode haver mais de um por projeto. Revisa e valida | projeto(s) que coordena |
| **Equipe de M&A** | Privilégios parecidos com os do coordenador de projeto ("vamos pensar…"). Cadastra estrutura e metas | a definir |
| **Coordenação de programa** | Existe na instituição, mas **não precisa ser papel no sistema**. Fica só registrada no cadastro do Programa (pode haver mais de uma pessoa) | — |
| **Coordenação geral / direção** | **Vê tudo** | global |
| **Organização parceira executora de subprojeto** | Com os papéis de coordenador e de assessores dentro dela | subprojeto(s) |

**H13. Visibilidade**
- As regras ainda não existem, porque até agora há um só projeto. Proposta do gestor:
  - **cada usuário acessa apenas os dados dos projetos em que tem algum papel**;
  - alguns usuários do IEB podem **ver tudo**: talvez os coordenadores gerais e quem está mais envolvido no desenvolvimento e no acompanhamento dos projetos.

**H14. Prazo de registro**
- Espera-se o preenchimento **pouco tempo depois da atividade**, mas ele pode ser feito depois, **sempre antes do relatório parcial ou final**.

**H15. Planejamento e revisão de metas**
- A **equipe de M&A cadastra** a estrutura e as metas. Ainda é preciso otimizar isso com um script, como já citado em G2.
- **É muito importante guardar todo o histórico.** Essas informações em geral **já foram enviadas aos financiadores**. Uma revisão precisa de **acompanhamento e justificativa** para a alteração.

**H16. Fechamento**
- O **coordenador de projeto e a equipe de M&A** consolidam.
- A iniciativa está em fase inicial: **todo o acompanhamento ainda é feito em planilhas e documentos paralelos.**
- **Objetivo:** com o tempo, o sistema passa a gerar a maior parte dessas informações e a **fornecer informações qualificadas** para que os responsáveis escrevam os relatórios narrativos.

**H17. E-mail com PDF**
- Quem preencheu recebe o e-mail, como **comprovante**.
- Às vezes o PDF pode servir como **ficha de registro pessoal** ou das **próprias organizações**.

## Implicações (a validar)

1. **Ciclo com validação:** rascunho → finalizado (pelo assessor) → **validado** (pelo coordenador). O coordenador pode alterar, e é preciso definir o que entra no realizado (pergunta H-a).
2. **Papel por projeto**, e não global. Os mesmos papéis valem dentro dos subprojetos das parceiras. Há uma exceção global: "ver tudo".
3. **Visibilidade por papel:** o fato de hoje todo registro finalizado ser visível a todos diverge da regra desejada.
4. **PC-02 (prazo):** o "X dias" não é fixo. A referência é o **período de reporte** (registro pendente antes do relatório parcial ou final), e pode haver um alerta suave de "atividade sem registro após N dias" (pergunta H-b).
5. **Metas versionadas:** meta original, revisões, justificativa, quem revisou e quando. É preciso dizer o que foi enviado ao financiador. Liga-se a DEC-29 (metas por ano) e DEC-27.
6. **Planilhas paralelas:** são a principal fonte de conhecimento fora do sistema e entram no inventário do Bloco I.

## Respostas de acompanhamento (gestor, 14/11/2026)

- **H-a. Aprovado ("ok"):** o sistema mostra dois números, **finalizado** e **validado**. O "olhar vivo" exibe ambos, e o relatório usa só o validado.
- **H-b. Referência do alerta.** O gestor perguntou qual seria a referência. O assistente explicou que o sistema **não sabe quando uma atividade deveria ocorrer**, porque o cadastro não tem datas planejadas, e propôs três referências. O gestor **concordou com as recomendações, com N = 10**:
  - **(a) Agora:** alerta de **rascunho não finalizado 10 dias depois da data de encerramento** da atividade informada no registro. O dado já existe.
  - **(b) Quando os períodos de reporte do projeto/financiador estiverem no sistema** (DEC-27/28): alerta de atividades do plano **sem nenhum registro** no período, 30 dias antes do prazo do relatório.
  - **(c) Futuro:** atividade com **data planejada** (cronograma trazido pela planilha-modelo) e sem registro.
  - **PC-02** passa a ser reescrita com essas referências.
- **H-c. Sim:** quando o coordenador altera um registro, o sistema guarda **quem mudou o quê** (auditoria) e **avisa o autor**.

## Perguntas de acompanhamento (originais)

- **H-a.** O realizado conta a partir da **finalização** ou só depois da **validação** do coordenador?
- **H-b.** Um alerta de "atividade sem registro" após N dias é útil? Se for, qual N?
- **H-c.** Quando o coordenador **altera** um registro de outra pessoa, o sistema deve guardar quem mudou o quê (auditoria) e avisar o autor?
