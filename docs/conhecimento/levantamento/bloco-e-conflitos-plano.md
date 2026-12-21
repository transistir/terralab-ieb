# Levantamento — Bloco E: conflitos com o `fase2-plano.md`

Status: **validado em 2026-11-13**; registro de origem (issue transistir/terralab-ieb#62); vigente em `decisoes/`. Respostas do gestor em 13/11/2026.

**Procedência (E8):** as regras C1–C10 e as decisões complementares que estão na skill saíram de uma sessão do gestor (Eduardo) com o GitHub Copilot em 13/11/2026. O Bloco C, deste levantamento, registra a revisão dessas regras pelo gestor.

| # | Item do plano | Encaminhamento |
|---|---|---|
| E1 | B1: FK única registro → TI | **Aprovado: redesenhar.** B1 passa a ser "locais da atividade" (vários). O território alcançado fica para depois. |
| E2 | B2: coerência projeto/componente/atividade | **Aprovado (ver abaixo):** B2a, validação da cadeia na finalização; B2b, apuração e painéis leem a hierarquia a partir da atividade; rotina de correção para mudanças raras no cadastro. |
| E3 | A5 / DEC-2: período por meta | **Aprovado:** criar a vigência no Projeto e simplificar o A5. A trava contra sobreposição por meta fica para o futuro controle anual. |
| E4 | A3: participações sem eventos | **Aprovado:** manter o A3. Os participantes de eventos vão para uma issue própria, depois do desenho do preenchimento (C2). |
| E5 | DEC-6: IEB-PART sem meta | **Aprovado:** o IEB-PART é exceção explícita à regra "indicador sem meta não fica disponível para registro". |
| E6 | DEC-5: sobreposição TI/UC | **Aprovado:** o adiamento continua. A sobreposição geográfica entre TI e UC é um problema diferente da dupla contagem do mesmo território (C4). |
| E7 | Contagem por ocorrência (parcerias, produtos, contratos, leis/políticas, redes, pequenos projetos, fundos) | **Sem regra geral.** A contagem depende do indicador e da atividade e precisa ser planejada caso a caso, na ficha de cada indicador. |

## E2 — o que está em aberto

**Fato (código):**

- No catálogo, a hierarquia é Projeto → Componente → Atividade → Subatividade.
- O registro (`AtividadeRegistro`) guarda **três ligações separadas**: projeto, componente e atividade (`src/ieb/models_registros.py:30-34`). Elas podem divergir da hierarquia do catálogo.
- **Não existe entidade nem campo "Objetivo"** no código.
- `Componente` só tem nome e código, sem descrição.

**Resposta do gestor (E2.1):** o formulário já tem regras para garantir a coerência. A sequência projeto → componente → atividade → subatividade é importante no preenchimento: é ela que leva o usuário até a atividade e a subatividade certas. Pedido: revisar se as regras atuais estão corretas.

**Resposta do gestor (E2.2, objetivos):** a forma depende do financiador (opção iii). **Por enquanto, segue a estrutura atual** (sem Objetivo). Registrar como questão aberta para os modelos de relatório.

### Revisão das regras de coerência (verificada no código em 13/11/2026)

**O que já está correto:**

| Regra | Onde |
|---|---|
| A tela filtra em cascata: os componentes são os do projeto, as atividades são as do componente e as subatividades são as da atividade, além de "Outros" | `views/ajax.py:23-52` |
| O servidor rejeita uma subatividade que não pertence à atividade enviada | `forms.py:72-81` (queryset filtrado) |
| Para finalizar, projeto, componente e atividade precisam estar preenchidos | `views/atividade_form.py:143-152` |
| Nos dados de produção, nenhum registro está incoerente | `p1-estado-dados.md:42` (0 casos) |

**Lacunas encontradas:**

1. **O servidor não confere se o componente pertence ao projeto, nem se a atividade pertence ao componente.** A coerência hoje depende só da cascata da tela. Uma página aberta em duas abas, um rascunho antigo ou uma falha de JavaScript podem gravar uma combinação incoerente, e a finalização não detecta. Esse é o escopo original do B2.
2. **O rascunho é salvo sem nenhuma validação** (decisão de 10/06/2026). Isso é intencional, mas significa que toda a coerência tem de ser verificada **na finalização**.
3. **Mudanças no cadastro não chegam aos registros.** Se uma atividade muda de componente, o registro continua com o componente antigo. Além disso, as fontes de leitura já divergem:
   - as **metas** são filtradas pelo cadastro (`atividade__componente__projeto`, em `dashboard_monitoramento.py:158`);
   - os **registros** são filtrados pelo campo gravado (`projeto_id`, em `dashboard_monitoramento.py:112`).

   Depois de uma mudança no cadastro, a meta e o realizado de um mesmo componente passariam a vir de fontes diferentes.

**Proposta (a validar):**

- **O formulário não muda.** A cascata continua igual para quem preenche.
- **B2a.** Na finalização, o servidor confere projeto ⊃ componente ⊃ atividade ⊃ subatividade. É o B2 original.
- **B2b.** Toda apuração e todo painel leem a hierarquia **a partir da atividade**, ou seja, do cadastro, para que meta e realizado venham da mesma fonte. Isso implementa a decisão C9.
- **Resposta do gestor (E2.3):** atividades **quase nunca** mudam de componente. **Aprovado:** B2a + B2b, mantendo os campos gravados no registro. Para os raros casos de mudança no cadastro, criar uma rotina de correção (sincronização) dos registros afetados.
