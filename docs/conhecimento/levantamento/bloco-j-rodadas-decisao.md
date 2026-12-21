# Levantamento — Bloco J: rodadas de decisão após a análise especializada

Status: **validado pelo gestor em 14/11/2026** ("Sim" ao resumo do entendimento comum). Issue transistir/terralab-ieb#62.

**Origem:** uma análise especializada independente, de gestão de projetos/M&A e arquitetura do conhecimento, avaliou os blocos A–I, o plano aprovado e o código. Os achados foram transformados em perguntas, feitas em 5 rodadas (Q1–Q31). A resposta "sim" aceita a recomendação do assistente. O texto em itálico é contexto do assistente, não resposta do gestor.

## Rodada 1

| # | Tema | Resposta do gestor |
|---|---|---|
| Q1 | Meta pactuada com o financiador | **(b), com precisão:** o cadastro das metas é **por atividade**. Na elaboração do projeto, a meta do projeto é a **soma das metas das atividades**. É bom **registrar o número inicial reportado** e **armazenar todo o histórico**, para rastrear toda a informação. |
| Q2 | Período de reporte mínimo (projeto, financiador opcional, tipo parcial/final, datas, prazo, aberto/fechado), separado da DEC-27 | Sim |
| Q3 | Situação do plano no catálogo muda **na validação** (até a validação existir, muda na finalização) | Sim |
| Q4 | O autor reabre só o que está finalizado e não validado; um registro validado só é reaberto pelo coordenador ou pela equipe de M&A, com justificativa | Sim |
| Q5 | Enquanto não houver validação, o relatório usa o finalizado, com aviso | Sim |
| Q6 | Política mínima de dados pessoais, numa issue de segurança separada: anexos só para quem tem papel no projeto; mídia autenticada; IA só com agregados e textos sem nomes; consentimento para imagem | Sim |
| Q7 | Recortes territoriais: realizado a partir dos registros, planejado a partir do cadastro, ambos rotulados | Sim. **Detalhar no futuro** |
| Q8 | Cadastro de organizações só no Terralab, com campos compatíveis com o núcleo futuro, marcado como "proposta institucional" | Sim. A iniciativa Terralab + Veredas **está ativa**; a integração ainda vai acontecer, e ela também está em desenvolvimento, com alterações recentes. **Em algum momento pode ser feito um novo comparativo.** |
| Q9 | A ficha do indicador declara o nível (produto, resultado ou impacto), o meio de verificação e o critério de validação; a planilha-modelo ganha uma coluna "resultado do quadro lógico" | Sim |

## Rodada 2

| # | Tema | Resposta do gestor |
|---|---|---|
| Q10 | Meta do projeto quando a soma não funciona: a ficha declara a regra; nos indicadores de contagem distinta e de estado, a meta do projeto é informada diretamente, com alerta de divergência | **(b).** Fazer uma **rodada sobre os indicadores atuais**: como estão configurados, o que representam, como funciona a equivalência com os indicadores do IEB e outros pontos. |
| Q11 | Versões do plano de metas (inicial + revisões, com justificativa, autor, data e comunicação ao financiador); nada é sobrescrito | Sim |
| Q12 | Realizado já reportado: ao fechar um período, guardar uma cópia só-leitura do reportado; ajustes posteriores são exibidos com motivo | **(b)** |
| Q13 | Data do próximo relatório | "Preciso conferir, mas **é no final de 2026, provavelmente**." |
| Q14 | Abrir a issue de segurança agora, com base na configuração do repositório e sem acessar produção | Sim |
| Q15 | Artefatos `relacoes.md` e `registro-dicionario.md` (nas tarefas T10 e T11) | Sim |
| Q16 | Termos que confundem no glossário, com "não confundir com" e "estado no sistema" (existe, planejado ou proposta) | Sim |
| Q17 | Proporcionalidade: complementar decisões existentes em vez de criar IDs novos; INDEX gerado por script; rodadas com tempo limitado | Sim |
| Q18 | Conferência do conhecimento com um coordenador e um assessor antes do C1 | Sim. O gestor vai revisar com os coordenadores. **No momento certo, avaliar se a conferência bloqueia o C1.** Planejar essa validação/revisão. |

## Rodada 3

| # | Tema | Resposta do gestor |
|---|---|---|
| Q19 | Relatório do fim de 2026: (b) teste dos números do sistema contra a planilha nos 3 pilotos; (c) cópia manual do que foi enviado, como primeira versão reportada e primeira versão do plano de metas; (d) cópia anonimizada como referência para o modelo de relatório | Sim |
| Q20 | Ordem das rodadas depois do PR-A: indicadores atuais e equivalências → modelo de relatório → planos → qualitativo → organizações → eventos × pessoas → subprojetos | Sim |
| Q21 | O gestor faz o merge do PR #1 (#60) com "Create a merge commit"; depois disso, o PR-A é montado | Sim |
| Q22 | Abrir agora só a issue de segurança; as demais issues futuras são abertas depois do PR-C | Sim |
| Q23 | Conteúdo do adendo 2: decisões, efeitos no plano, issues futuras e uso do relatório de 2026 | Sim. **Garantir uma boa organização, clara, de tudo o que está sendo decidido.** Publicar **só depois que tudo estiver consolidado e o gestor aprovar.** |

## Rodada 4

| # | Tema | Resposta do gestor |
|---|---|---|
| Q24 | A ficha declara a regra de agregação da linha de base (igual à da meta), a data e a fonte | Sim |
| Q25 | O cadastro de Instituição passa a ser o cadastro único de Organização com papel (executora, parceira, beneficiária), incluindo o IEB; a migração vai para a rodada de organizações | Sim |
| Q26 | E-mail com PDF | **Lista de presença: a decidir** (ver Q30). Mesmo na cópia para a pessoa, é informação importante, mas é preciso **sempre avisar sobre a sensibilidade dos dados** e garantir formas de **proteger o acesso de quem não faz parte da equipe**. **Sim** para a lógica de envio ao e-mail da conta do autor. Ressalva: **hoje nem todos os e-mails estão cadastrados**, e o gestor vai abrir essa frente. |
| Q27 | A definição de um indicador só muda por nova versão, e os números históricos continuam ligados à versão em que foram apurados | Sim, **mas planejar melhor** (na rodada de indicadores) |
| Q28 | Campo opcional "Público" nas decisões, preenchido quando a decisão não vale para o IEB | Sim |
| Q29 | Salvaguardas e mecanismo de queixas como questão aberta, a verificar na rodada do modelo de relatório | Sim |

## Rodada 5

| # | Tema | Resposta do gestor |
|---|---|---|
| Q30 | O PDF para o autor (e-mail da conta) inclui a lista de presença, com aviso de dados sensíveis e orientação para não repassar. A cópia para fora da equipe vai sem a lista e sem nomes, só com um link que exige login e papel no projeto | Sim |
| Q31 | Transição: enquanto faltarem e-mails, enviar para o e-mail digitado na versão sem a lista, avisar o autor para cadastrar o próprio e-mail, e levantar quantos usuários estão sem e-mail (tarefa da issue de segurança) | Sim |

## Encaminhamentos

- **Com o gestor:**
  - merge do PR #1 (Q21);
  - confirmar a data do relatório de 2026 (Q13);
  - frente de cadastro de e-mails (Q26);
  - sessão com os coordenadores (Q18).
- **Com o assistente:**
  - abrir a issue de segurança (Q14, Q22);
  - escrever o rascunho do adendo 2 e entregá-lo para aprovação antes de publicar (Q23).
- **Rodadas futuras, na ordem da Q20:** a primeira é a de indicadores atuais e equivalências, que inclui Q10, Q24 e Q27.
