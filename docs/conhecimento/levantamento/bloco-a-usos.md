# Levantamento — Bloco A: usos e usuários

Status: **validado em 2026-11-13**; registro de origem (issue transistir/terralab-ieb#62); vigente em `decisoes/`. Respostas do gestor, 13/11/2026.
Não é decisão aprovada; serve de insumo para o plano e para o registro de decisões.

## A1. Quem usa

| Perfil | O que faz | Onde |
|---|---|---|
| Usuário de campo / equipe | Preenche os formulários de registro de atividade | Formulários |
| Coordenador(a) de projeto (às vezes da própria equipe) | Consulta registros e dashboards para acompanhar o projeto | Registros, dashboards |

Uso pretendido: **"olhar vivo"** do status de execução de cada projeto.

## A2. Momento mais crítico

Fechar os **relatórios para financiadores**. A periodicidade depende do financiador (anual, meio do projeto, final). O relatório precisa:

- reunir todos os dados das atividades de forma sistematizada;
- permitir gerar **textos narrativos** a partir da informação do projeto, quando ela for boa.

## A3. Referência institucional

Ainda **não existe** um documento institucional de referência: definição de indicadores institucionais e estratégia de monitoramento. Esse processo ainda vai acontecer no IEB, e **esta iniciativa pode servir de referência para ele**.

## Implicações levantadas (a validar)

1. **Dois modos de uso** com exigências diferentes:
   - **Olhar vivo (contínuo):** registros e metas atualizados, pendências visíveis.
   - **Fechamento (periódico):** recorte por período do financiador, consolidação e narrativa.
2. **Consumidor novo: IA geradora de narrativa.** A qualidade do texto depende do que é registrado no formulário, tanto nos campos descritivos quanto no vínculo entre atividade, resultado e indicador. A base de conhecimento precisa dizer à IA o que cada dado significa, para que ela não invente. Isso reforça o formato legível por modelos locais (Ollama).
3. **A qualidade na entrada é estratégica.** O que não é bem capturado no formulário não pode ser recuperado no relatório.
4. **Definições institucionais ainda abertas.** As decisões precisam separar:
   - "decisão do sistema/projeto" (vale agora);
   - "proposta para a definição institucional" (pode mudar).

   Evitar fixar no código definições que o IEB ainda vai deliberar.
