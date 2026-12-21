# Levantamento — Bloco C: conceitos e termos

Status: **validado em 2026-11-13**; registro de origem (issue transistir/terralab-ieb#62); vigente em `decisoes/`. Respostas do gestor, 13/11/2026.
Cada item vira uma entrada de glossário e/ou de decisão. "Questão aberta" significa que não há regra; nenhum agente deve inventar uma.

## C1. Pessoas

- **Confirmado:** a medida conta **participações**, não pessoas únicas.
- **Motivo:** hoje não há cadastro que identifique cada pessoa.
- **Futuro:** a identificação pode vir da lista de presença. Ainda não está decidido.

## C2. Participantes de eventos e Pessoas

- **Questão aberta, avaliar com cuidado.** O número de participantes do evento reflete o número de participantes da atividade, então a relação com Pessoas **pode ser inferida**.
- Falta pensar a **lógica no preenchimento**: de onde vem o dado, como evitar a dupla contagem e o que a pessoa que preenche vê.
- Precisa de desenho próprio antes de virar código.

## C3. Local da atividade × território alcançado

- **Confirmado, vale por enquanto.**
- Local é onde a atividade ocorre, e pode haver vários. Território alcançado exige vínculo explícito com o registro ou o resultado.
- ProjetoTI e AtividadeTI são contexto de planejamento e não servem como evidência de alcance.

## C4. Territórios, hectares e ações por território

- **Confirmado:** são três medidas distintas e não há dupla contagem.
- **Nuance de área:**
  - **Hectares herdados da área total do território** (ex.: a área da TI) não podem ser contados em duplicidade. Um território conta uma vez só, mesmo com várias atividades.
  - **Indicadores de área restrita** (intervenções dentro de um território, como duas áreas distintas de reflorestamento na mesma TI) podem somar mais de uma intervenção no mesmo território. Nesse caso cada intervenção tem área própria.
- A regra depende de o indicador usar a **área do território** ou a **área da intervenção**. Isso deve constar na ficha de cada indicador.
- **Complemento do gestor (revisão do plano, 13/11/2026):** existem **tipos diferentes de indicador de área**.
  - **Área herdada:** soma os atributos (ha) dos elementos relacionados, como TI, UC, PA e TUC, sem repetir o mesmo território.
  - **Área de intervenção:** o usuário informa os ha da intervenção, e esse valor se soma ao das demais intervenções da atividade até atingir a meta.
  - **O modo é uma característica do indicador**, não de cada registro.
- **Divergência observada no código** (nota do assistente, não é resposta do gestor; corrigida na revisão do plano): o modo é escolhido **na tela**, pelas flags do indicador, mas o servidor não o valida. Os dois cálculos discordam: a **criação** do registro soma `ha_restrito` com os territórios, e o **recálculo** (`signals.py::recalcular_area`) substitui a soma pelo `ha_restrito`. O detalhamento vai para a ficha `mapa/area-hectares.md`, e o tratamento para uma issue própria.

## C5. Organizações envolvidas

- **Confirmado** como está na skill: conta só envolvimento efetivo em atividade realizada, com identidade estável. Financiador não conta.
- Unidades locais e regionais podem contar separadamente.

## C6. Meta

- **Confirmado:** a meta é definida por atividade. As metas do projeto e do componente são a soma das metas das atividades.
- **Ênfase do gestor:** a meta agregada é **informação importante no recorte de projeto e de componente**. Ela precisa aparecer com destaque nessas visões, mesmo sendo derivada.

## C7. Linha de base e percentual

- **Confirmado:** a base é o ponto inicial e a meta é o alvo, e o percentual mede o avanço entre as duas.
- O cálculo atual (`realizado ÷ meta`, sem a base) diverge disso.
- A fórmula exata depende do tipo de cada indicador (incremento, acumulado, distinto, qualitativo). Isso fica na ficha do indicador.

## C8. Período

- **Confirmado:** o período geral pertence ao Projeto, e o período por meta é exceção. A data do fato é o início da atividade, e a data em que o registro foi feito é guardada à parte.
- **Futuro, registrar como observação:** **controle de metas por ano**. Alguns financiadores exigem. Não entra agora.

## C9. Mudança histórica

- **Confirmado:** se uma atividade muda de componente, os registros antigos acompanham a mudança. Não há foto da época.

## C10. Indicadores do financiador e equivalências

- **Confirmado, com precisão:** é **necessário desagregar** os resultados. A mesma informação deve poder ser analisada:
  - sob os indicadores **IEB**, somando os equivalentes;
  - **somente sob os do financiador**.
- **Futuro:** subcontratados podem usar a ferramenta para medir os próprios indicadores. Nesse caso será possível **escolher se os indicadores deles contam para o IEB**, sempre por meio das equivalências.
- **Ressalva:** os indicadores institucionais do IEB **podem mudar no futuro**, quando houver a definição institucional (ver Bloco A, A3). Por ora, segue o que está planejado.
- **Implicação:** as equivalências precisam ser dados versionáveis, não regra fixa no código.
