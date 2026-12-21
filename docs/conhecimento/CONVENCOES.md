# Convenções da base de conhecimento

Este arquivo diz **como a base de conhecimento do Terralab-IEB é organizada e mantida**. Vale para pessoas e para qualquer IA, inclusive modelos locais (Ollama). A porta de entrada é o [INDEX.md](INDEX.md).

- **Para que serve a base:** orientar o **desenvolvimento** do sistema e a **execução do monitoramento** dos projetos: o olhar vivo da coordenação e o apoio aos relatórios para financiadores, inclusive narrativas assistidas por IA.
- **Origem destas convenções:** plano aprovado e adendos 1 e 2 (comentários na issue transistir/terralab-ieb#62) e levantamento em [levantamento/](levantamento/bloco-f-revisao-plano.md).

## 1. Onde fica cada coisa

| O quê | Onde | Observação |
|---|---|---|
| Plano de implementação | comentário na issue | Rascunho local não é versionado e é apagado depois de publicado |
| Decisão (regra vigente) | `decisoes/<ID>-<slug>.md` | Uma decisão por arquivo; **fonte única** da regra |
| Termo | `glossario/<tema>.md` | Uma entrada por termo |
| Relações entre entidades | `relacoes.md` | Uma linha por relação |
| Conceito → código, fichas de indicador | `mapa/` | Comportamento observado do código fica **só** aqui |
| Perguntas que o sistema precisa responder | `perguntas/` | `PC-NN` |
| Registro de origem (respostas do gestor) | `levantamento/bloco-<x>-<tema>.md` | Literal; não é regra vigente |
| Documentos de apoio antigos | `docs/referencia/` | Referência histórica, não normativa |
| Índice | `INDEX.md` | Gerado pelo verificador |

Uma regra nunca é copiada por extenso em outro arquivo: cita-se o ID.

## 2. IDs e citação

| Tipo | Formato | Onde é definido |
|---|---|---|
| Decisão legada | série `D` da fase 1 (ex.: `D1a`, `D5`) e série `DEC` da fase 2, até 14 (IDs originais mantidos) | `decisoes/` |
| Decisão nova | `DEC-NN`, a partir de 15 | `decisoes/` |
| Termo | `G-<SLUG>` em maiúsculas | título `### G-<SLUG> — Termo` |
| Pergunta de competência | `PC-NN` | título `## PC-NN — …` |

- `DEC-NN`, `PC-NN` e `G-<SLUG>` podem ser citados soltos, e o verificador confere que existem.
- `D<n>` é ambíguo. Em arquivos novos, aparece só como link para o arquivo da decisão. Ficam isentos o texto migrado literalmente, `docs/rev_nov26/` e `levantamento/`. É convenção; o verificador não confere.
- **Rótulos de levantamento não são IDs globais.** Cite-os junto do bloco: Q1–Q31 = bloco J; K1–K15 = bloco K; G1–G10 = perguntas do bloco G; F-G1–F-G9 = achados da revisão do plano, no bloco F.
- **Issues e PRs:** sempre por extenso, `transistir/terralab-ieb#N` ou `epassarojr/terralab-ieb#N`. O `#N` sozinho aponta para o repositório onde o texto está.

## 3. Modelo de decisão

```markdown
# DEC-NN — Título curto da regra

- ID: DEC-NN
- Tipo: domínio
- Status: aprovada
- Data: AAAA-MM-DD
- Aprovada por: Nome (papel)
- Origem: levantamento — [bloco e item](../levantamento/bloco-x.md)
- Alcance: sistema
- Público: (opcional) IEB e parceiras
- Impacto no plano: (opcional) item do plano afetado
- Substitui: —
- Substituída por: —
- Relacionadas: DEC-NN

## Decisão
Texto da regra, sem detalhes de implementação.

## Consequências
- O que muda. Comportamento atual do código: ver o mapa.

## Em aberto
- O que ainda não está decidido. Nada é inventado.

## Histórico
- AAAA-MM-DD — aprovada em <origem>.
```

| Campo | Regra |
|---|---|
| `Tipo` | `domínio`, `técnica` ou `processo` |
| `Status` | `aprovada`, `a confirmar`, `adiada` ou `substituída` |
| `Data` / `Aprovada por` | Obrigatórios em `aprovada` e `substituída`; data ISO |
| `Alcance` | `sistema` (vigente, orienta o código) · `proposta institucional` (insumo para a definição futura do IEB) · `sistema + proposta institucional` · `processo` (só com `Tipo: processo`) |
| `Público` | Opcional. Preencher quando a decisão não vale (só) para o IEB, por exemplo para organizações parceiras |
| `Impacto no plano` | Opcional. Item do plano de implementação afetado, com o encaminhamento |
| `Substitui` / `Substituída por` | Citam IDs existentes, com reciprocidade; `substituída` exige o alvo |
| Seções | `## Decisão` e `## Histórico` são obrigatórias |

- **Complemento** que não muda a regra entra datado no Histórico, sem ID novo.
- **Proporcionalidade:** complementar uma decisão existente é preferível a criar outra.

## 4. Glossário

```markdown
### G-EXEMPLO — Termo

- Definição: o que significa na gestão dos projetos.
- Não confundir com: termos parecidos e a diferença.
- Nome no código: `Modelo.campo` (ou "não existe").
- Estado no sistema: existe | planejado | proposta
- Decisões: DEC-NN
- Dono: Nome (papel)
- Status: aprovada | a confirmar
```

## 5. Tipos de conhecimento e autoria

Nunca misture estes tipos no mesmo trecho sem rótulo:

| Tipo | Como aparece |
|---|---|
| Fato do código | `arquivo::símbolo` e a data em que foi verificado; só no `mapa/` |
| Comportamento observado | "comportamento observado, não é regra aprovada" |
| Decisão aprovada | arquivo em `decisoes/` com `Status: aprovada` |
| A confirmar / adiada | `Status` correspondente e seção "Em aberto" |
| Proposta técnica | "proposta, não aprovada" |
| Recomendação do assistente | em itálico nos levantamentos, marcada como do assistente |

- Teste existente e comportamento legado **não** confirmam uma regra.
- **Autoria nos levantamentos:** a resposta do gestor é registrada literalmente; o contexto do assistente vai em itálico; a nota de código diz "nota do assistente (código)". Origem: [bloco K, K16](levantamento/bloco-k-revisao-adendo-2.md#rodada-4-revisão-do-pr-a-16112026).

## 6. Formato para qualquer IA

- **Limites por arquivo:** até **24 KB** e **400 linhas** (registros de origem e referências ficam isentos). A skill tem limite de 160 linhas.
- **Formato:** Markdown puro, PT-BR acentuado, sem frontmatter (só a skill tem `name` e `description`). Cada arquivo diz o que é, de onde vem e quais IDs relaciona.
- **Instruções neutras:** "pergunte ao gestor", "rastreie as referências do símbolo". Nada de termos de ferramenta de um fornecedor.
- **Receita para modelo local:** carregue a skill e o `INDEX.md`; depois, só os arquivos dos IDs da tarefa. **Orçamento por pacote:** skill + INDEX + arquivos da tarefa somam no máximo **~8k tokens**. Se passar, divida a tarefa.
- **Pacote mínimo:** skill + INDEX + 1 ficha ou 1 decisão. As decisões citadas pela ficha vão num segundo pacote, se não couberem. O INDEX cresce a cada decisão; um INDEX compacto (só IDs, ou um por tema) é proposta, não aprovada.
- **Dados pessoais:** a IA, inclusive a local, recebe só agregados e textos sem nomes de pessoas. A base não contém dados pessoais. Origem: [bloco J, Q6](levantamento/bloco-j-rodadas-decisao.md#rodada-1).
- **Sem RAG nesta fase.** A navegação é pelo INDEX e pelas citações de ID. Origem: [bloco K](levantamento/bloco-k-revisao-adendo-2.md).

## 7. Índice e verificador

- O `INDEX.md` é **gerado** e não deve ser editado à mão.
- O verificador fica em `ferramentas/` (ver o README de lá) e roda no CI dos PRs que tocam `docs/`, `.github/skills/` ou `ferramentas/`.
- **Escopo do verificador:** todas as regras em `docs/conhecimento/` e na skill; só links e rastreio em `levantamento/`, `docs/rev_nov26/` e `docs/referencia/` (o levantamento também entra no INDEX).
- Todo `.md` dentro do escopo precisa estar rastreado pelo Git.
- Blocos de código (```` ``` ```` ou `~~~`) são isentos das citações e dos links; código inline não é.

## 8. Manutenção

Ao mudar uma regra de domínio:

1. Atualize ou crie a decisão em `decisoes/`, com o Histórico datado.
2. Atualize o glossário, o mapa, as fichas e as PCs afetados, citando só IDs.
3. Gere o INDEX e rode o verificador.
4. Preencha o checklist de conhecimento do PR.

Mudanças no `AGENTS.md` vão em PR próprio.

## 9. Rodada de elaboração

A base cresce em **rodadas** com o gestor, um tema por vez. Toda implementação que revise o código de uma regra de domínio começa por uma rodada com **muitas perguntas**, para que a revisão reflita a gestão real dos projetos, e não só o que o código ou os documentos dizem.

1. **Pauta:** um tema, saído do "em aberto" do INDEX ou de uma issue futura. A rodada tem **tempo limitado**.
2. **Levantamento:** perguntas guiadas, com as respostas registradas literalmente em `levantamento/bloco-<x>-<tema>.md`.
3. **Formato das perguntas:** numeradas, cada uma com contexto curto e a recomendação do assistente, escritas para que "sim" aceite a recomendação.
4. **Fatos antes de perguntas:** o que pode ser verificado no código ou nos documentos é verificado pelo assistente, e não perguntado. Origem dos itens 3 e 4: [bloco K, K16](levantamento/bloco-k-revisao-adendo-2.md#rodada-4-revisão-do-pr-a-16112026).
5. **Consolidação:** decisões novas ou alteradas vão para `decisoes/`; glossário, relações, fichas, mapa e PCs são atualizados.
6. **Verificação:** verificador verde e checklist do PR preenchido.
7. **PR pequeno** por rodada, contra `epassarojr:develop` quando a rodada acontece em `epassarojr/terralab-ieb`, ou contra `transistir:develop` quando acontece em `transistir/terralab-ieb` (DEC-31).
