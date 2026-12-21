> **Referência histórica, não normativa.** Decisões vigentes: `docs/conhecimento/INDEX.md`.

# Avaliação do plano + engenharia do conhecimento + LLM local (v2)

> Data: 2026-07-02 · **v2** · Relatório de agente de análise crítica sobre o [plano da ferramenta de gestão de informação integrada](plano-ferramenta-institucional-unica.md) e a [análise comparativa](analise-comparativa-cepf-gestao.md).
>
> Mudanças em relação à v1: Parte A condensada (conteúdo mantido), Parte B atualizada à luz da Parte D, **nova Parte C** (engenharia do conhecimento como método da etapa de detalhamento) e **nova Parte D** (LLM local self-hosted em médio prazo). Veredicto consolidado ao final.

## Parte A — Análise crítica do plano

### Pontos fortes

- **Ancoragem empírica:** o plano deriva de análise de código real, com mapa entidade-a-entidade (seção 2.3 da análise) já feito. Não é planejamento abstrato.
- **Sequenciamento correto de risco:** F0/F1 reversíveis e de valor imediato; desmontagem do mega-documento Mongo (F3) só depois de base estável. M5 como *integração* com a ferramenta financeira existente — e não construção — é a decisão mais madura do documento.
- **Princípios de design provados no próprio código:** cadastro único/papéis datados, plano separado de execução, multi-doador como configuração (`IndicadorFinanciador` generalizado), soft-delete universal.
- **Honestidade epistemológica:** módulos declarados como hipótese revisável, com teste de arquitetura previsto; regras de transição (paralelo por um ciclo real de relatório, `fonte: veredas|terralab`) mostram experiência com migração.

### Fragilidades e riscos não cobertos

1. **Capacidade vs. escopo sem números.** F0–F5 com 2 devs, sem estimativa por fase nem critério de corte ("se F3 estourar, o que sai?"). A própria análise alerta que "reescrita grande sem reforço de equipe estagna no meio" — falta converter o alerta em mecanismo (go/no-go por fase, escopo mínimo viável por módulo).
2. **Qualidade de dados como fase implícita.** Datas em string BR, vínculos sem constraint, `pessoas` polissêmico: o plano cita, mas não reserva capacidade explícita para limpeza/reconciliação — que historicamente consome 30–50% de migrações assim. A "governança do dado" (decisão em aberto nº 4) é **pré-requisito de F1**, não decisão paralela: sem dono do cadastro, a reconciliação por e-mail/CNPJ não tem árbitro.
3. **Gestão de mudança ausente.** Não há plano de adoção, treinamento nem critério de aceite pelos usuários ao aposentar páginas em F4. Risco real: plataforma tecnicamente superior rejeitada pela equipe CEPF.
4. **Custo da operação dupla.** Entre F1 e F4 haverá dois bancos, duas UIs e uma API de compatibilidade — overhead não orçado e sem prazo máximo.
5. **LGPD e dados sensíveis de comunidades indígenas/beneficiários.** Auditabilidade está prevista, mas não classificação de dados, base legal, consentimento nem retenção. Origem étnica é **dado sensível** (art. 5º, II da LGPD); para uma ONG com esse público, proteção de dados deveria ser princípio de design nº 6. *(Este ponto ganha desdobramento na Parte D: é o argumento central para inferência local de LLM.)*
6. **Dependência de calendário externo.** Ciclos de relatório Danida/CEPF deveriam ancorar os marcos do roadmap (janelas de congelamento, momentos de corte).
7. **Ordem F2 antes de F3 tem dependência oculta:** "papéis por projeto" e "editais que originam projetos" exigem `Projeto` como entidade canônica — F2 precisa de ao menos um Projeto-stub no núcleo.

### A etapa de detalhamento: adequada, mas subespecificada metodologicamente

O tripé previsto (fichas + relações caracterizadas + teste de coesão) é sólido. A v1 apontou cinco lacunas — validação por consultas reais, walkthrough com instâncias reais, profiling formal como insumo, artefato versionável, timebox — que permanecem válidas. **A Parte C desta v2 desenvolve essas lacunas em um método completo**, emprestado da engenharia do conhecimento, em vez de apenas listá-las.

### A hipótese núcleo + M1–M5 resiste?

Em geral sim, com três rearranjos prováveis que o teste de coesão deve confirmar: **M2 é fino demais** (tende a ser absorvido pelo núcleo/M1 ou fundido com M3); **M3 mistura captação upstream com o ciclo de subvenção a beneficiários** (o segundo provavelmente emerge como módulo "Subvenções" próprio — é quase um produto de *regranting*); **salvaguardas** têm ciclo operacional estruturalmente idêntico a M&A e a coesão deve puxá-las para M4.

## Parte B — GraphRAG: seria útil? (atualizada)

### B.1 Três coisas que não podem ser confundidas

**(a) GraphRAG como técnica de recuperação para LLMs** (Microsoft GraphRAG e derivados): pipeline que usa um LLM para *extrair* entidades e relações de um **corpus de texto não-estruturado**, monta um grafo, detecta e sumariza comunidades, para responder perguntas *globais* que RAG vetorial responde mal. Custo dominante: indexação via LLM e reindexação a cada atualização. Variantes de 2025–26 mudaram a economia (LazyGraphRAG adia a extração para a consulta; LightRAG corta o custo de indexação em ordens de magnitude).

**(b) Banco de grafos operacional** (Neo4j etc.): **irrelevante para o IEB** — um Postgres normalizado com FKs *já é* um grafo tipado com integridade referencial. As consultas do IEB (papéis, planejado×realizado, agregações por território/doador) são joins e agregações, o forte do SQL.

**(c) Modelagem ontológica/ER clássica:** artefato de *design humano* e governança semântica — o que a etapa de detalhamento já prevê e a Parte C sistematiza. Não requer tecnologia de grafo. O erro clássico é escorregar de "vamos fazer uma ontologia leve" para "precisamos de GraphRAG/Neo4j".

### B.2 Os três casos de uso, avaliados

**(i) Acelerar o detalhamento extraindo entidades de códigos e documentos — overkill absoluto.** O "corpus" são ~70 models Django (schema explícito), 21 coleções Mongo e alguns documentos institucionais; cabe em contexto de LLM em sessão interativa — a seção 2.3 da análise comparativa **já é** esse mapa. Caminho barato: `graph_models` (django-extensions), profiling de schema do Mongo, LLM interativo para fichas-rascunho que as oficinas validam.

**(ii) M&A — "que lições emergem dos relatos de 2025?" — o único caso legítimo, mas ainda não.** GraphRAG existe para inferir por LLM a estrutura que um corpus não tem — e **os relatos do IEB já nascem estruturados** (FK para projeto, atividade, data, território, equipe). "Lições de 2025" decompõe-se em `SELECT` + concatenação dos campos narrativos + sumarização por LLM numa chamada. Com centenas a poucos milhares de relatos curtos/ano, o recorte filtrado cabe na janela de contexto de qualquer modelo atual.

**(iii) Memória institucional.** Dado majoritariamente estruturado no Postgres: text-to-SQL/tool-use responde com precisão e auditabilidade que RAG não oferece (resposta vem de query verificável). O acervo documental histórico (PDFs, atas) é o único pedaço genuinamente não-estruturado — e começa com RAG vetorial simples.

### B.3 Custos que o plano não pode absorver agora

Pipeline de indexação + reindexação incremental + avaliação de qualidade = um subsistema a manter, com 2 devs que já carregam F0–F5. O dado que alimentaria o GraphRAG (relatos consolidados) só existe depois de F4 — indexar agora é indexar dois silos que o plano vai extinguir. Custo de adiar ≈ zero.

### B.4 O que fazer no lugar (resolve ~80% por ~5% do custo)

1. **Agora (detalhamento):** `graph_models` + profiling Mongo + LLM interativo nas fichas. Zero infra nova.
2. **F1–F3:** views/materialized views para as consultas transversais — o problema é resolvido pela migração ao Postgres, não por grafo.
3. **F4:** Postgres FTS em português (`tsvector`) + **pgvector** com embeddings nos campos narrativos (atualização incremental via Celery — a infra ociosa ganha uso).
4. **F4+:** LLM com tool-use sobre o banco (text-to-SQL + busca vetorial como ferramentas). A ontologia leve do detalhamento é exatamente a documentação de schema que faz text-to-SQL funcionar.

### B.5 O veredicto muda com a perspectiva de LLM local? (novo)

Pouco — e no sentido de **reforçar o caminho simples**. Uma GPU local dedicada (Parte D) zera o custo *por token* da indexação, o que torna um **LightRAG rodando no modelo local** um experimento viável pós-F4 sobre o acervo documental histórico (relatórios antigos, atas) — o único corpus genuinamente não-estruturado. Mas os dois argumentos centrais não dependem de custo de API: (a) a estrutura que o GraphRAG inferiria já existe como FKs; (b) o subsistema de indexação/reavaliação consome manutenção que 2 devs não têm. Além disso, a extração de entidades por modelos locais de 14–32B é visivelmente pior que por modelos de fronteira — o grafo inferido localmente seria de qualidade menor, exigindo ainda mais avaliação. **Gatilhos mantidos:** adotar variante leve só quando (a) corpus narrativo consolidado > ~10 mil documentos, (b) falhas documentadas de pgvector + SQL + sumarização por recorte, (c) F4 entregue e equipe com folga — com o adendo de que, satisfeitos os gatilhos, a versão local (LightRAG + modelo self-hosted) passa a ser a forma preferida do experimento, por coerência com a política de dados da Parte D.

## Parte C — Engenharia do conhecimento para a etapa de detalhamento (nova)

### C.1 Por que "engenharia do conhecimento" e em que dose

A etapa de detalhamento do plano (fichas + relações + teste de arquitetura) é, sem usar o nome, um projeto de engenharia do conhecimento: transformar conhecimento institucional disperso — em código, em documentos e **na cabeça das pessoas** — em artefatos explícitos que sustentem o modelo de dados. A disciplina oferece um repertório testado para isso; o risco é importá-la na dose errada. Referências como CommonKADS (metodologia completa com modelos de organização, tarefa, agente, conhecimento, comunicação e projeto) ou ontologias formais em OWL editadas no Protégé com reasoners e SPARQL foram desenhadas para projetos com engenheiros de conhecimento dedicados. **Para uma ONG com 2 devs, o custo dessas ferramentas excede o benefício em quase todos os pontos** — exceto três, detalhados abaixo, onde o rigor barato paga muito: perguntas de competência, glossário governado e caracterização disciplinada de relações.

### C.2 A distinção que organiza tudo: explícito × tácito × procedimental

O detalhamento do plano, como está, captura bem o conhecimento **explícito** (o que já está em schema e documento) e ignora os outros dois tipos — que são exatamente onde mora o risco:

| Tipo | O que é no IEB | Onde está hoje | Destino no detalhamento |
|---|---|---|---|
| **Explícito** | ~70 models, 21 coleções, docs, manuais de doador | Código e documentos | Fichas e mapa (extração barata, LLM interativo ajuda) |
| **Tácito** | *Como avaliar um edital*; o que torna uma organização "elegível"; quando um relato está "bom o suficiente"; como reconciliar cadastros duplicados na prática | Na cabeça da equipe CEPF e Danida | **Elicitação em oficina** (C.5); vira critérios nas fichas e, quando couber, campos/estados no modelo |
| **Procedimental** | Fluxo de prestação de contas; calendário de relatórios; ciclo de salvaguardas; quem aprova o quê | Parcialmente em código (Veredas), parcialmente em prática | Diagramas de fluxo por processo; vira máquinas de estado e permissões no modelo |

O caso "como avaliar um edital" é emblemático: o fluxo `ben_selec_projeto` do Veredas registra o *resultado* da seleção, mas os *critérios* — o que faz uma proposta boa, que combinações de KBA/direção estratégica pesam, que sinais desqualificam — não estão em lugar nenhum do código. Com o Veredas mantido por um dev e a avaliação feita por poucas pessoas, isso é **risco de bus factor institucional**, não só lacuna de modelagem. A oficina de detalhamento é a oportunidade (talvez única, com esforço já orçado) de capturar isso. Nem tudo vira modelo de dados — e não deve virar: critério tácito capturado pode virar (a) campo estruturado, (b) checklist documentado no processo, ou (c) permanecer julgamento humano *registrado como tal* na ficha. A decisão consciente entre a/b/c é o que a engenharia do conhecimento acrescenta.

### C.3 Os artefatos, em dose proporcional

**1. Glossário / vocabulário controlado institucional.** Tabela versionada no repositório: termo, definição institucional (não técnica), sinônimos por contexto (o que Danida chama de X, CEPF chama de Y — ex.: "beneficiário" × "grantee" × "organização apoiada"), termo canônico escolhido, **dono institucional**, exemplos reais. É o artefato mais barato e o de maior retorno: resolve na prática a "governança do dado" (fragilidade nº 2 da Parte A — cada termo com dono é cada cadastro com árbitro), evita que as oficinas gastem tempo em disputas terminológicas recorrentes e, adiante, vira insumo direto dos prompts de text-to-SQL (sinônimos são o que usuários digitam). **Formato: Markdown com tabela, no repo.** SKOS (prefLabel/altLabel/broader) só se um dia o IEB quiser publicar o vocabulário para interoperabilidade com terceiros — não agora.

**2. Fichas por elemento** (já previstas no plano) — acrescentar às fichas três campos vindos da disciplina: *(i)* as **3–5 perguntas de competência** que a entidade precisa responder (item 4); *(ii)* **conhecimento tácito associado** (que julgamentos humanos envolvem esta entidade? quem os detém?); *(iii)* **fonte e qualidade do dado atual** (resultado do profiling: % preenchido, variações de formato).

**3. Ontologia leve versionada — escolha de notação.**

| Notação | Prós | Contras | Veredicto |
|---|---|---|---|
| **YAML (dicionário de dados) + Mermaid ER gerado** | Zero toolchain novo; legível por não-dev; diff no git; Mermaid renderiza no GitHub | Sem validação automática; disciplina manual para manter YAML↔diagrama coerentes | **Começar aqui.** Um script de ~100 linhas gera o Mermaid a partir do YAML — elimina o contra principal |
| **LinkML** | YAML também, mas com schema validável; gera ER, docs HTML, JSON Schema, classes Python; ponte natural para o modelo Django | Toolchain a aprender e manter; curva para não-devs lerem o YAML cru | **Migrar se/quando pagar:** se o mapa estabilizar e a geração automática (docs de schema para o LLM, validação de dados migrados) virar rotina, a migração YAML→LinkML é quase mecânica |
| **SKOS / OWL + Protégé** | Padrão formal, reasoning | Ferramenta e formalismo que ninguém no IEB usará no dia a dia; reasoning não responde nenhuma pergunta do IEB que SQL não responda | **Não.** Overkill claro para 2 devs |

O essencial não é a notação, é o **contrato de versionamento**: mapa vive no repo, mudanças estruturais viram ADRs curtos ("por que salvaguardas foram para M4"), e o mapa é a *fonte* do modelo Django — nunca o contrário depois que F2 começar.

**4. Perguntas de competência (competency questions) — o critério de validação.** Em vez de validar a ontologia por inspeção ("parece completo?"), validá-la contra 30–60 perguntas reais coletadas das equipes: *"quem está alocado em quê agora?"*, *"planejado × realizado por território no semestre?"*, *"quais organizações já receberam subvenção em mais de um ciclo?"*, *"que relatos mencionam desafios de logística em TIs do Acre?"*. Cada CQ registra: quem perguntou, frequência, forma esperada da resposta (número, lista, mapa, texto), prioridade. O teste é mecânico: **traçar cada CQ como caminho no mapa de relações** — se a pergunta não é respondível por um caminho de entidades/relações/atributos, falta algo no mapa; se uma entidade não aparece no caminho de nenhuma CQ, é candidata a corte ou simplificação. Isso substitui, com vantagem, a validação "por coesão estrutural" como critério único do teste de arquitetura. E há um bônus decisivo, desenvolvido na Parte D: **o conjunto de CQs com suas respostas SQL-ouro é, pronto, o conjunto de teste do futuro text-to-SQL** — o artefato de validação de 2026 vira o benchmark de avaliação contínua da LLM de 2027+, de graça.

### C.4 O encadeamento dos artefatos

```
profiling (Mongo + graph_models Django)      [dado como É]
        │
        ▼
glossário v0 (rascunho por LLM) ──oficina──► glossário v1 governado (termo+dono)
        │                                          │
        ▼                                          ▼
fichas por elemento (definição + tácito + qualidade do dado)
        │
        ▼
mapa de entidades e relações (YAML+Mermaid; natureza, cardinalidade,
temporalidade, obrigatoriedade, dono — por relação)
        │
        ▼
perguntas de competência ──traçadas no mapa──► teste da arquitetura (+ card sorting)
        │                                          │
        ▼                                          ▼
modelo de dados (models Django ← mapa)      ADRs de rearranjo
        │
        ▼
documentação de schema para LLM (COMMENT ON / docstrings geradas do mapa
+ glossário de sinônimos) ──► text-to-SQL (Parte D); CQs = conjunto de teste
```

Cada artefato alimenta o seguinte e nenhum é descartável depois: glossário e mapa viram governança permanente; CQs viram testes; a documentação de schema vira o prompt do LLM.

### C.5 Elicitação do tácito nas oficinas — técnicas práticas

Nenhuma exige facilitador especialista:

- **Card sorting** (oficina de abertura, 45 min por equipe): as ~40 entidades do inventário da seção 2.3 em cartões; cada equipe agrupa como fizer sentido e nomeia os grupos. Testa **empiricamente** a hipótese núcleo+M1–M5: se os agrupamentos da equipe CEPF divergirem dos módulos propostos (ex.: juntarem edital+seleção+parcelas+prestação num grupo "subvenção"), isso é evidência direta para o rearranjo previsto na Parte A. Coesão percebida por quem opera ≥ coesão estrutural imaginada por quem modela.
- **Laddering** (entrevistas curtas, 30 min): cadeias de "por quê" sobre casos concretos — *"por que esta proposta foi aprovada e aquela não?"* → critérios; *"por que este relato voltou para ajuste?"* → o que é qualidade de relato. É a técnica que extrai o "como avaliar um edital" da cabeça da equipe.
- **Cenários / walkthrough** (oficina de fechamento): 3–5 projetos reais (1 Danida, 2 CEPF, 1 encerrado, 1 problemático) caminhados ponta a ponta pelo mapa — do edital/negociação à prestação final. Fichas abstratas escondem casos que instâncias reais expõem em minutos.
- **Teach-back:** ao final de cada oficina, um dev explica o que entendeu de volta à equipe, que corrige. Barato e elimina os mal-entendidos que só apareceriam no código.

### C.6 Processo proposto (quem, o quê, artefato) — integrado às oficinas do plano

| Passo | Quem | O quê | Artefato | Esforço |
|---|---|---|---|---|
| 0. Preparação | 2 devs | `graph_models` no Django; profiling das 21 coleções Mongo; glossário-rascunho e fichas-rascunho via LLM interativo | `er-terralab.svg`, `profiling-mongo.md`, `glossario-v0.md`, fichas v0 | 1–2 semanas |
| 1. Oficina de abertura (uma por equipe: Danida, CEPF, adm.) | devs + equipe | Card sorting das entidades; revisão do glossário (sinônimos, termo canônico, **dono por termo**) | Glossário v1 governado; agrupamentos fotografados | ½ dia × 3 |
| 2. Oficinas temáticas (núcleo primeiro, depois por módulo-hipótese) | devs + operadores do tema | Fichas das entidades do tema; laddering nos pontos de julgamento (avaliação de edital, qualidade de relato, elegibilidade) | Fichas v1 com tácito e CQs preliminares | ½ dia por tema, timebox rígido |
| 3. Consolidação (entre oficinas) | devs | Mapa de relações em YAML; Mermaid gerado; relações caracterizadas (natureza, cardinalidade, temporalidade, obrigatoriedade, dono) | `mapa-entidades.yaml` v1 + diagrama | contínuo |
| 4. Coleta e priorização de CQs | devs + gestores | Consolidar 30–60 perguntas de competência com prioridade e forma de resposta; para as ~20 prioritárias, escrever o SQL-ouro sobre o modelo proposto | `competency-questions.md` (futuro test set do text-to-SQL) | 1 semana |
| 5. Teste da arquitetura | devs | Traçar cada CQ no mapa; walkthrough dos 3–5 projetos reais; confrontar com os agrupamentos do card sorting; registrar rearranjos | Mapa v2 + ADRs + relatório de cobertura das CQs | 1 semana |
| 6. Derivação | devs | Modelo de dados (models Django) derivado do mapa; documentação de schema (`COMMENT ON`, docstrings) gerada do mapa+glossário | Migrations F1/F2; schema documentado | início de F1/F2 |

Regras de proporção: entidades do núcleo com profundidade total; periféricas com ficha "rasa" aceita; **nenhuma oficina sem timebox**; fichas v0 geradas por LLM entram como material a corrigir, nunca como verdade — corrigir é mais rápido e engaja mais que criar do zero.

### C.7 Onde o formalismo seria overkill — e onde o rigor paga

**Overkill (não fazer):** CommonKADS completo (os modelos de organização/tarefa/agente são substituídos, nesta escala, pelas fichas + fluxos + CQs); OWL/Protégé/reasoners (nenhuma inferência lógica que o IEB precise; SQL responde tudo); SKOS formal sem caso de publicação; alinhamento formal de ontologias entre Danida e CEPF (a tabela de sinônimos do glossário resolve); qualquer ferramenta que a equipe não vá abrir depois das oficinas.

**Onde o rigor paga (não economizar):** *(i)* **dono por termo no glossário** — é a governança do dado operacionalizada, pré-requisito de F1; *(ii)* **caracterização completa de cada relação** — temporalidade e obrigatoriedade mal decididas são exatamente o que gera retrabalho de migração em F3 (a lição do `pessoas` polissêmico do Mongo); *(iii)* **CQs com SQL-ouro** — horas de trabalho que compram o critério de validação da ontologia *e* o benchmark perpétuo do text-to-SQL; *(iv)* **elicitação do tácito da equipe CEPF** — o conhecimento de maior risco de perda da instituição, e a janela é agora, com as oficinas já orçadas.

## Parte D — LLM local (self-hosted) em médio prazo (nova)

### D.1 Justificativa: o caso é forte, e é de política, não de moda

A fragilidade nº 5 da Parte A (LGPD ausente do plano) encontra aqui seu desdobramento natural. Os dados do IEB incluem **dados pessoais sensíveis por definição legal** (origem étnica de beneficiários indígenas — LGPD art. 5º, II, com regime reforçado no art. 11), dados de localização de comunidades e dados financeiros de beneficiários. Enviar esses dados a APIs comerciais de LLM significa: transferência internacional (arts. 33+), dependência dos termos de retenção/treino do fornecedor, e — além da LGPD — uma questão de **soberania de dados** que para comunidades indígenas é também compromisso político da ONG (princípios tipo CARE, cada vez mais exigidos por doadores). Inferência local elimina a transferência na raiz: o dado sensível nunca sai da infraestrutura do IEB. É o caso de uso onde LLM local se justifica *mesmo custando mais* que API — porque o comparável não é "API barata × GPU cara", é "caso de uso viável × caso de uso juridicamente/politicamente inviável".

Dois cortes honestos, porém: (a) LLM local **não é** automaticamente conforme à LGPD — classificação de dados, base legal, minimização e controle de acesso continuam necessários (quem pode *perguntar* sobre beneficiários é decisão de permissão, não de infraestrutura); (b) nem todo caso de uso envolve dado sensível — e isso abre o caminho faseado de D.3.

### D.2 Arquitetura alvo realista (estado 2026)

**Classes de modelo × hardware:**

| Classe | Exemplos (open-weights) | VRAM (Q4) | Hardware | Custo aprox. |
|---|---|---|---|---|
| 7–14B | Qwen3 14B, Mistral Small, Phi-4 14B | 8–12 GB | 1× RTX 4090/5090, até 4060Ti 16GB | R$ 10–25 mil (estação) |
| **30–32B** ← alvo | **Qwen3 32B, Qwen2.5-Coder-32B** | ~16–20 GB | **1× GPU de 24–32 GB** (RTX 4090 24GB / 5090 32GB) | **R$ 25–45 mil (estação completa)** |
| 70–72B | Llama 3.3/4 70B, Qwen 72B | 36–42 GB | 48 GB: 2× 3090/4090 usadas, ou L40S / RTX 6000 Ada | R$ 45–90 mil |

Referências de preço 2026: RTX 5090 (32 GB) a ~US$ 3.000–3.600 no exterior — no Brasil, com impostos, R$ 25–35 mil só a placa; o caminho custo-efetivo comprovado é **2× RTX 3090 usadas (48 GB agregados)** por fração disso, ao custo de mais manutenção. A classe **30–32B em uma GPU de 24–32 GB é o sweet spot** para o IEB: Qwen2.5-Coder e sucessores nessa faixa estão entre os melhores modelos abertos em text-to-SQL, e a família Qwen tem multilinguismo forte — relevante porque **benchmarks brasileiros (SBC/STIL) documentam queda mensurável de acurácia em text-to-SQL quando a pergunta é em português vs. inglês**, o que reforça tanto a escolha de modelo quanto a necessidade do conjunto de teste em pt-BR (as CQs!).

**Stack de serving:** **Ollama** para pilotos e uso de poucos usuários (simplicidade operacional máxima — importa com 2 devs); migrar para **vLLM** apenas se concorrência real o exigir. **Embeddings locais** (BGE-M3 ou multilingual-E5 — multilíngues, rodam até em CPU) alimentando o **pgvector** já previsto em F4 — ou seja, a busca semântica pode ser 100% local *antes* mesmo da LLM generativa local existir.

**Padrão de uso: tool-use/text-to-SQL sobre o Postgres**, não chatbot geral: o modelo recebe (a) a pergunta do gestor, (b) a documentação de schema **gerada da ontologia leve** (Parte C — `COMMENT ON` + glossário de sinônimos), (c) ferramentas: executar SQL num **papel read-only sobre views curadas** (nunca tabelas cruas — as views são também o ponto de aplicação de permissões e mascaramento), busca vetorial no pgvector, e nada mais. Resposta final cita a query executada — **auditável**, ao contrário de RAG por similaridade. Escopo estreito é a mitigação principal do risco de qualidade: um 32B local não conversa como um modelo de fronteira, mas gerar SQL sobre um schema bem documentado com 30 entidades é tarefa onde a faixa 32B já é competente.

### D.3 Caminho faseado: API comercial primeiro ou local desde o início?

O trade-off, honestamente:

- **Local desde o início** (por política): coerência máxima; mas paga-se o hardware antes de saber se os casos de uso valem, desenvolve-se contra um modelo mais fraco (iteração mais lenta), e o risco real do projeto — *"ninguém usa"* — não é mitigado por soberania.
- **API comercial primeiro** (pragmático): valida casos de uso com o melhor modelo disponível; mas exige disciplina rigorosa sobre o que sai — e **pseudonimização de dados relacionais do IEB é frágil**: projeto+território+data reidentifica uma comunidade em segundos. Prometer "API só com dados pseudonimizados" e cumprir de verdade é mais difícil do que parece.

**A saída está na anatomia do text-to-SQL:** para *gerar* a query, o modelo precisa ver **schema + pergunta — não as linhas do banco**. Isso permite um híbrido com exposição quase nula:

1. **Piloto (durante F4):** API comercial em modo *schema-only* — o modelo vê a documentação de schema (gerada da ontologia) e a pergunta; a SQL gerada roda **localmente**; a *redação* da resposta a partir dos resultados usa API **somente** quando o resultado é agregado/não-sensível (contagens, somas por programa), e modelo local pequeno (já via Ollama, GPU modesta ou até a estação de um dev) quando envolve linhas com pessoas/territórios. As **CQs com SQL-ouro são o benchmark desde o dia 1**: acurácia de execução medida automaticamente.
2. **Decisão de hardware (fim de F4 / F5):** com casos de uso provados e a diferença de acurácia entre API e modelo local **medida no benchmark de CQs** (não estimada), o IEB decide a classe de GPU com dados. Se o 32B local atinge, digamos, ≥85% das CQs prioritárias, compra-se a estação de 24–32 GB; se não, avalia-se 70B/48 GB ou espera-se a próxima geração de modelos.
3. **Operação local (pós-F5):** todo o loop (geração de SQL + redação) no modelo local; API comercial permanece opcional apenas para tarefas sem dado sensível (ex.: rascunho de texto institucional).

### D.4 Encaixe no roadmap F0–F5

| Fase | Entrega LLM | Observação |
|---|---|---|
| Detalhamento (agora) | Glossário, mapa, **CQs com SQL-ouro**, schema documentado | A engenharia do conhecimento (Parte C) já produz *tudo* que o text-to-SQL precisará — custo marginal zero |
| F1–F3 | Nada em produção | Só disciplina: manter `COMMENT ON`/docs de schema atualizados a cada migration (gerados do mapa) |
| F4 | pgvector + **embeddings locais** (BGE-M3); FTS pt-BR; **piloto text-to-SQL** API schema-only sobre views curadas; benchmark de CQs automatizado | Celery ocioso executa a indexação incremental |
| F4→F5 | Decisão de hardware baseada no benchmark; aquisição; deploy Ollama | Go/no-go com números, coerente com a crítica nº 1 da Parte A |
| F5+ | Loop completo local; sumarização de relatos por recorte SQL; relatórios a doador assistidos | vLLM só se concorrência exigir |
| pós-F5 | Experimento LightRAG **local** sobre acervo documental histórico | Somente se gatilhos B.5 satisfeitos |

### D.5 Custos e riscos

- **Hardware:** R$ 25–45 mil (estação 24–32 GB) a R$ 45–90 mil (48 GB) + energia (~300–600 W sob carga) + sala/UPS. Não é o custo dominante.
- **O custo dominante é gente:** com 2 devs que carregam F0–F5, a LLM local é mais um subsistema (drivers/CUDA, atualização de modelos, monitoramento, regressões de prompt). Mitigações: Ollama (não vLLM) até que doa; escopo estreito (SQL + sumarização, não chatbot geral); **avaliação contínua automatizada pelas CQs** — sem isso, a qualidade degrada silenciosamente a cada troca de modelo e ninguém tem tempo de perceber. Regra dura: **LLM local só entra depois de F4 entregue** — se F3/F4 atrasarem, a GPU espera.
- **Qualidade em português:** gap documentado pt-BR vs. inglês em modelos abertos; mitigar com família multilíngue forte (Qwen), glossário de sinônimos no prompt, e benchmark em pt-BR desde o piloto.
- **Risco de expectativa:** usuários comparam com ChatGPT; comunicar o escopo ("responde perguntas de gestão sobre nossos dados, com a query à mostra") e mostrar a auditabilidade como vantagem, não como limitação.

## Veredicto e recomendações

**Plano geral: aprovado com as ressalvas da Parte A** — governança do dado como pré-requisito de F1, go/no-go por fase, gestão de mudança e LGPD como princípio de design nº 6.
**Detalhamento: adotar o método da Parte C** — glossário governado + fichas com tácito + mapa YAML/Mermaid versionado + card sorting/laddering/walkthrough nas oficinas + **perguntas de competência com SQL-ouro como critério de validação**. Sem CommonKADS, sem OWL/Protégé, sem Neo4j.
**GraphRAG agora: não** (inalterado). A estrutura que ele inferiria já existe como FKs; o corpus narrativo é pequeno e nasce indexado. Banco de grafos: não, em nenhuma fase. Reavaliar LightRAG só pós-F4, com gatilhos B.5 — e, se vier, na forma **local**.
**LLM local: sim, em médio prazo, pelo caminho faseado** — caso forte por LGPD/soberania (dados sensíveis de comunidades indígenas); piloto text-to-SQL com API em modo *schema-only* durante F4 (dados não saem, só schema + pergunta); decisão de hardware pós-F4 **medida no benchmark de CQs**; alvo realista: modelo 32B (família Qwen) em GPU de 24–32 GB (R$ 25–45 mil), servido por Ollama, com tool-use read-only sobre views curadas do Postgres + pgvector com embeddings locais.
**A costura que amarra tudo:** a etapa de detalhamento é o único investimento que serve simultaneamente ao modelo de dados (2026), à governança do dado e ao text-to-SQL local (2027+) — as competency questions escritas nas oficinas são o conjunto de teste perpétuo da LLM. Fazer o detalhamento bem-feito é o caminho crítico de todo o resto.

### Referências

- [LazyGraphRAG (Microsoft Research)](https://www.microsoft.com/en-us/research/blog/lazygraphrag-setting-a-new-standard-for-quality-and-cost/)
- [Graph RAG in 2026: A Practitioner's Guide](https://medium.com/graph-praxis/graph-rag-in-2026-a-practitioners-guide-to-what-actually-works-dca4962e7517)
- [The GraphRAG Cost Cliff](https://medium.com/graph-praxis/the-graphrag-cost-cliff-how-33-000-became-33-in-eighteen-months-be1b0fbe37e4)
- [GraphRAG vs LightRAG](https://www.ragdollai.io/blog/vectorrag-vs-graphrag-vs-lightrag)
- [microsoft/graphrag — discussão de custos](https://github.com/microsoft/graphrag/discussions/440)
- [Best Open-Source LLMs to Self-Host in 2026: VRAM Tier Guide (Spheron)](https://www.spheron.network/blog/best-open-source-llms-self-host-2026-vram-guide/)
- [Best Local LLMs by VRAM Tier 2026 (PromptQuorum)](https://www.promptquorum.com/local-llms)
- [LLM GPU Buyer's Guide (April 2026) — corelab.tech](https://corelab.tech/llmgpu/)
- [What to Buy for Local LLMs (April 2026) — Julien Simon](https://julsimon.medium.com/what-to-buy-for-local-llms-april-2026-a4946a381a6a)
- [Benchmarking LLMs for Text-to-SQL em português (SBC/STIL)](https://sol.sbc.org.br/index.php/stil/article/download/37817/37595/)
- [CodeS: Open-source Language Models for Text-to-SQL (SIGMOD)](https://dl.acm.org/doi/10.1145/3654930)
- [LinkML — Linked Data Modeling Language](https://linkml.io/)
