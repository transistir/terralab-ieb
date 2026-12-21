# Levantamento — Bloco G: entidades e relações

Status: **validado pelo gestor (partes 1–3)** (issue #62, rodada de adensamento, 14/11/2026).
O mapa abaixo descreve **o que o código tem hoje** (`src/ieb/models*.py`, lido em 14/11/2026). Descrever o código não confirma nenhuma regra. As respostas do gestor entram na seção "Respostas".

## G-A. Mapa atual por camada (comportamento do código)

### 1. Estrutura institucional
- **Programa**: agrupa projetos (M2M). É diferente de Área Temática, que classifica atividades.
- **Projeto**: `nome` e `nome_fant`. Tem M2M com Programa e com **Financiador**, e `projeto_pai` (subprojetos). **Não tem vigência.**
- **Financiador**: `nome` e `sigla` única.
- **Instituição**: `nome` e `sigla`.
- **Equipe**: `nome`, `cargo` e `cpf`, com FK para Instituição. *Pelos campos, parece representar uma pessoa, não um grupo.*
- **MembroEquipe**: liga um usuário do sistema a uma Equipe.
- **EquipeProjeto**: Equipe ↔ Projeto. Define quem pode registrar no projeto.

### 2. Planejamento (catálogo do projeto)
- **Componente**: FK para Projeto **e para Instituição**.
- **Atividade**: FK para Componente.
- **Subatividade**: FK para Atividade.
- **Portfólio de indicadores**: ProjetoIndicador e ProjetoIndicadorFin (Projeto ↔ indicador).
- **Meta / MetaFinanciador**: por **Atividade** e indicador, com `base`, `meta`, `data_inicio` (opcional) e `data`.
- **Contexto de planejamento**:
  - ProjetoTI e AtividadeTI (terras indígenas);
  - ProjetoOI, AtividadeOILocal e AtividadeOIRegional (organizações indígenas);
  - AtividadeAreaTematica.

### 3. Indicadores
- **Indicador (IEB)**:
  - `codigo`, `nome`, `descricao` e `reporte`;
  - `tipo`, um entre 13 valores: pessoas, organizações, área, áreas protegidas, eventos, planos, parcerias, recursos mobilizados, produtos, contratos, redes, pequenos projetos e fundos;
  - cerca de 25 flags `desag_*`, que definem o que o formulário coleta (sexo/idade/PCT, tipo de organização, modo de área, tipo de território, tipo de evento).
- **IndicadorFinanciador**: os mesmos campos, mais FK para Financiador e `equivalente_ieb` (FK única para um Indicador IEB).

### 4. Execução (registro)
- **AtividadeRegistro**:
  - projeto, componente, atividade e subatividade (ou "outro" em texto);
  - `equipe_projeto` e `equipe_adicional`;
  - `local` em texto livre;
  - `data_inicio` e `data_final`;
  - `descricao` (mínimo de 80 caracteres para finalizar);
  - status rascunho/finalizado e soft-delete.
- **Anexos**: fotos e **lista de presença** (arquivo).
- **15 satélites de resultado**: cada um liga um registro a **um** indicador, IEB *ou* do financiador:

| Satélite | O que guarda |
|---|---|
| Pessoas | contagens: total, homens, mulheres, jovens, PCT, servidor; foco |
| Organizacoes | **só contagens** por tipo (sem identificar a organização); foco |
| Evento | formações, seminários, encontros, reuniões, participantes |
| Area / AreasProtegidas | territórios M2M (TI, UC, PA, TUC) + `ha_restrito` / contagem |
| Planos | plano do catálogo + nova situação (com histórico) |
| Parcerias, Produtos, Contratos, Leis | M2M com itens de catálogo |
| Mobilizados, Rede, PequenoProjeto, Fundo, AtividadeRegistroModelo | valores ou itens próprios |

### 5. Catálogos de referência
- **Territórios**: TIs (área, etnia, município, UF, região, geometria), UC, PA, TUC, Aldeia e IGATI.
- **Pessoas indígenas**: Indígena e FormaçãoIndígena.
- **Organizações**: OIsLocal e OIsRegional (com CNPJ e representante) e Parceria.
- **Produtos e normas**: Plano (M2M com TIs, situação), Lei, Produto, Contrato e Modelo.
- **Saúde e educação**: DSEI, Polo, Posto, Casai, AIS, Escola, Professores, CR e CTL. *O assistente não achou uso desses catálogos fora do formulário/admin; a confirmar.*

## G-B. O que as rodadas anteriores pedem e o modelo ainda não tem

| Conceito | Origem | Situação no código |
|---|---|---|
| Vigência do Projeto | DEC-19 (C8) | não existe |
| Vários locais por atividade; território alcançado | DEC-15 (C3) | `local` em texto livre único |
| Organização com identidade estável | DEC-17 (C5) | o satélite só guarda contagens; há 5 entidades de organização separadas |
| Pessoa identificada | C1 (futuro) | só contagens; a lista de presença é arquivo |
| Modo de área por indicador | DEC-16 | flags na tela, sem validação no servidor |
| Objetivo / resultado esperado | DEC-26 (adiada) | não existe |
| Período de reporte do financiador | DEC-27/28 | não existe |
| Destaque qualitativo ligado a resultado | PC-07 | *(corrigido em 14/11/2026 após a análise especializada; a versão anterior dizia "só a `descricao`", o que estava errado)* o registro tem `descricao`, `desafios`, `propostas`, `sucesso`, `melhores_praticas` (até 255 caracteres cada) e `comentarios`, sem ligação a resultado/indicador |
| Data de criação do registro | DEC-19 | não existe |

## G-C. Perguntas ao gestor

Ver a conversa de 14/11/2026. As respostas entram abaixo.

## Respostas

### Parte 1: estrutura (gestor, 14/11/2026)

**G1. Equipe**
- "Equipe" representa **uma pessoa que participa de um projeto**.
- A mesma pessoa pode estar em **mais de um projeto ao mesmo tempo** e registrar em qualquer um deles.
- **Adicionar a pessoa ao projeto a habilita a registrar.**
- Ponto a avaliar: a ligação entre "Equipe" e o usuário do Django.
- *Nota do assistente (código):* `MembroEquipe` faz essa ligação, com um usuário OneToOne para uma Equipe (`models_projetos.py::MembroEquipe`). O nome "Equipe" é enganoso, porque designa uma pessoa. O glossário deve registrar isso. Também não existe relação entre a pessoa e o **Programa** em que ela está alocada (ver G4).

**G2. Instituição responsável**
- Um componente pode ter ações do **IEB**, que é o gestor deste projeto, e também de **instituições parceiras**, com subcontratos.
- Por isso, a instituição responsável deve ficar **no nível da atividade**, não do componente.
- Algumas atividades podem ter **mais de uma instituição responsável**.
- **Necessidade nova:** um **modelo de tabela (planilha) padronizado**, que um script automatizado use para cadastrar no banco a estrutura do projeto: projeto, componentes, atividades, instituições, equipes etc.
- *Nota do assistente (código):* hoje é `Componente.instituicao`, uma FK única. Os importadores existentes são específicos de um projeto (`importar_atividades_dinamarca`, `importar_metas`, em JSON). Não há modelo genérico.

**G3. Subprojeto**
- É um **subprojeto dentro de um projeto maior**, que permite subcontratos com projetos menores.
- Organizações parceiras podem executar projetos.
- O subprojeto deve ser **monitorado pela mesma estrutura**, com as informações **dialogando com o projeto pai**.
- *Relaciona-se com:* C10 e DEC-21. O subcontratado escolhe se os indicadores contam para o IEB, por meio de equivalências.

**G4. Programa, Área Temática e outros recortes**
- **Por enquanto, segue o formato atual.**
- O IEB tem diferentes **programas**, e as **equipes (pessoas) estão alocadas nesses programas**. Existem também **áreas temáticas**, que são informação válida.
- **Região, bioma e povo** podem vir **dos territórios cadastrados no próprio projeto**.
- **Futuro:** processamento geográfico e mapas que gerem essas informações e mostrem os territórios e os lugares onde as atividades ocorreram.

**G5. Catálogos de saúde, educação e pessoas indígenas**
- **Planos futuros:** ter um nível de gestão mais detalhado, com base organizada.
- O foco principal é **oferecer esse pacote de gestão a organizações parceiras** que estão em fortalecimento institucional.
- *Implicação:* esses catálogos ficam **fora do escopo do monitoramento atual**. O glossário os marca como "visão de produto futura".

### Parte 2: organizações, pessoas e resultados (gestor, 14/11/2026)

**G6. Organizações**
- "Organizações" representa **organizações da sociedade civil** e, em alguns casos, **organizações de governo**.
- **Uma mesma instituição pode ter mais de um papel:** executora, parceira ou beneficiária.
- **Financiadores ficam num cadastro à parte.** Dele pode sair um trabalho de entender as linhas apoiadas, as normas, os padrões de relato, os indicadores e outros aspectos de cada financiador.
- **OI Local e OI Regional** são a forma de organização da sociedade civil indígena, com representatividade em diferentes escalas. Podem vir de um **cadastro único de organizações**, de onde também viriam os **executores** do projeto.
- **Parcerias:** ficam no nível do indicador, e podem vir do cadastro geral de organizações.
- O gestor pediu a recomendação do assistente sobre um catálogo melhor de organizações (ver a conversa; a decisão está pendente).
- *Nota do assistente (código):* `Parcerias` é um satélite de resultado (registro + indicador) com M2M para o catálogo `Parceria`, que só tem nome e tipo. Não há ligação com nenhuma organização.

**G7. Escolher organizações numa lista no registro:** "Sim, fica melhor."

**G8. Pessoas**
- O número vem da **contagem da atividade**, na maioria das vezes da **própria lista de presença**. Por enquanto atende.
- **Futuro:** avaliar uma lista digital ou, em alguns casos, a **extração das informações de uma lista de presença física digitalizada**.

**G9. Um registro com vários indicadores**
- A ideia é que a equipe saiba quais indicadores estão sendo solicitados e preencha os valores de acordo, mesmo quando há mais de um.
- Provavelmente serão necessários **mais momentos de treinamento**, para nivelar o entendimento entre as equipes.
- O gestor pediu a recomendação do assistente (ver a conversa).

**G10. Foco**
- Os 4 focos são **eixos temáticos** do IEB.
- Pergunta do gestor: onde as Áreas Temáticas são definidas e onde entram?
- *Nota do assistente (código):* `AreaTematica` (nome, descrição) existe como catálogo **só no admin**, ligada a Atividade (M2M `AtividadeAreaTematica`). Não é usada no formulário, nos dashboards nem na apuração, e as entradas cadastradas ficam só no banco. Os 4 focos estão **fixos no código** (`models_resultados.py::FOCO_CHOICES`) e são configurados por atividade em `FocoAtividadeConfig`. Ou seja, são dois mecanismos paralelos para classificar a atividade.

### Parte 3: recomendações e respostas finais (gestor, 14/11/2026)

**G6, cadastro único de organizações.** O gestor aprovou a recomendação do assistente ("acho que assim atende"):
- **Organização**: cadastro único com nome, sigla, CNPJ opcional, natureza (sociedade civil, indígena, extrativista, governo…), escala (local, regional, nacional) e organização-mãe opcional (ex.: OI local → OI regional).
- **Papéis:** executora, parceira ou beneficiária, no projeto ou na atividade. Uma atividade pode ter várias executoras.
- **Envolvimento em registro:** a organização é escolhida numa lista, e isso alimenta DEC-17.
- **Financiador:** cadastro à parte, com linhas apoiadas, normas, padrões de relato e indicadores próprios.
- **A identidade** (correspondência e fusão) continua aberta (D11) e terá rodada própria.

**G6b, parceria.** Em geral, a parceria tem **um documento que a atesta no escopo do respectivo projeto**.
- *Leitura do assistente (a confirmar na rodada de organizações):* parceria = **instrumento** (acordo, com documento comprobatório) entre o projeto e uma ou mais organizações do cadastro único. Não é a organização em si.

**G9, orientação às equipes.** Isso pode vir das **rodadas de geração de conhecimento**. São desejáveis um **texto explicativo** (no formulário) e um **material explicativo em forma de guia**. A ficha de cada indicador é a fonte desse texto.

**G10, eixos temáticos × áreas temáticas: não são a mesma coisa.**
- **Eixos temáticos (4):** são as grandes linhas de ação do recorte institucional:
  - fortalecimento da sociedade civil;
  - governança territorial e ambiental;
  - defesa de direitos;
  - economias da sociobiodiversidade.

  São usados **como desagregações de alguns indicadores**. Correspondem ao "foco" atual.
- **Áreas temáticas:** são **mais específicas**, um detalhamento a mais no recorte temático da atividade. **A lista ainda será criada.**
- *Implicação:* manter os dois conceitos separados no glossário. O "foco" passa a se chamar **eixo temático**. A lista de áreas temáticas fica como pendência institucional, e não deve ser inventada.

### Implicações para a arquitetura (a validar)

1. **Dois públicos da ferramenta:**
   - o IEB, que monitora os próprios projetos;
   - organizações parceiras, que executam subprojetos e, no futuro, usam o pacote de gestão.

   As decisões precisam dizer para qual público valem.
2. **Responsabilidade por atividade:** Atividade ↔ Instituição, com uma ou mais instituições responsáveis. Isso substitui a FK no Componente e permite visões por executor.
3. **Subprojeto com a mesma estrutura:** a agregação para o projeto pai e as equivalências precisam de regra própria, a ser desenhada numa rodada.
4. **Carga padronizada do catálogo:** uma planilha-modelo mais um importador genérico. Isso vira uma issue futura, e a planilha também é conhecimento, porque documenta a estrutura do projeto.
5. **Recortes territoriais derivados:** região, bioma e povo saem dos territórios do projeto. Liga-se a uma futura camada geo (mapas).
