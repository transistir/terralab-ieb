# Glossário — organizações, parcerias e financiadores

Termos que mais se confundem no projeto (bloco J, Q16). Formato e campos: [CONVENCOES](../CONVENCOES.md#4-glossário). Nome no código verificado em 2026-11-16.

### G-ORGANIZACAO — Organização

- Definição: entidade do cadastro único (sociedade civil, indígena, extrativista, governo…), com escala (local, regional, nacional) e papéis no projeto ou na atividade: executora, parceira, beneficiária. Inclui o IEB.
- Não confundir com: G-FINANCIADOR (cadastro à parte); G-ORGANIZACAO-ENVOLVIDA (a métrica).
- Nome no código: não existe como cadastro único; hoje há `Instituicao`, `OIsLocal`, `OIsRegional` e o satélite `Organizacoes`
- Estado no sistema: proposta
- Decisões: DEC-33, [D11](../decisoes/D11-organizacoes.md)
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-INSTITUICAO — Instituição (responsável)

- Definição: organização responsável pela execução. Passa a ficar na atividade (uma ou mais) e o cadastro passa a ser o de Organização.
- Não confundir com: G-ORGANIZACAO-ENVOLVIDA.
- Nome no código: `Instituicao`; `Componente.instituicao`
- Estado no sistema: existe (na atividade: planejado)
- Decisões: DEC-33
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-OI — Organização indígena (OI)

- Definição: organização indígena local ou regional. Passa a ser uma organização do cadastro único, com natureza indígena e escala.
- Não confundir com: G-ORGANIZACAO-ENVOLVIDA.
- Nome no código: `OIsLocal`, `OIsRegional`, `OIRegLoc`, `ProjetoOI`, `AtividadeOILocal`, `AtividadeOIRegional`
- Estado no sistema: existe (no cadastro único: proposta)
- Decisões: DEC-33, DEC-17
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-ORGANIZACAO-ENVOLVIDA — Organização envolvida (métrica)

- Definição: organização com envolvimento efetivo em atividade realizada, com identidade estável, escolhida numa lista do cadastro. Financiador não conta; unidades locais e regionais podem contar separadamente.
- Não confundir com: G-ORGANIZACAO (o cadastro); ser parceira ou estar cadastrada no projeto.
- Nome no código: satélite `Organizacoes` (hoje com contagens digitadas)
- Estado no sistema: existe (escolha na lista: planejado)
- Decisões: DEC-17
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-PARCERIA — Parceria

- Definição: papel de organização parceira num projeto ou atividade; em geral há um documento que a atesta. Como resultado de indicador, é uma ocorrência contada caso a caso.
- Não confundir com: G-ORGANIZACAO-ENVOLVIDA.
- Nome no código: `Parceria` (catálogo), `Parcerias` (satélite)
- Estado no sistema: existe (parceria como instrumento: a confirmar)
- Decisões: DEC-33, DEC-23
- Dono: Eduardo (gestor); institucional a definir
- Status: a confirmar

### G-FINANCIADOR — Financiador

- Definição: quem financia o projeto, em cadastro à parte (linhas, normas, padrões de relato, indicadores). Não conta como organização envolvida.
- Não confundir com: G-ORGANIZACAO.
- Nome no código: `Financiador`
- Estado no sistema: existe
- Decisões: DEC-33, DEC-27, [D6](../decisoes/D6-financiadores.md)
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada
