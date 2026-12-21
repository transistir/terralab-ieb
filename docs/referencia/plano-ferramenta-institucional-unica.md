> **Referência histórica, não normativa.** Decisões vigentes: `docs/conhecimento/INDEX.md`.

# Plano: ferramenta de gestão de informação integrada (IEB) — v3

> Data: 2026-07-02 (v3) · Baseado na [análise comparativa](analise-comparativa-cepf-gestao.md) e incorporando a [avaliação crítica v2](avaliacao-plano-e-graphrag.md) (engenharia do conhecimento + LLM local).
>
> Mudanças da v3: governança da iniciativa por um **núcleo pequeno de pessoas**; **Etapa 0 de encaminhamentos imediatos** (oficinas de avaliação deste plano, levantamento da ferramenta financeira, inventário de acervos, demandas da comunicação, pessoas focais, configuração do servidor local); **acervos institucionais** (mídia e geográfico) incorporados à arquitetura; roadmap **híbrido** (datas no curto prazo, gatilhos no restante); método de detalhamento por engenharia do conhecimento; e trilha de IA/LLM local em médio prazo.
>
> **Este plano é um documento de trabalho: seu primeiro uso é ser levado às oficinas de avaliação com o núcleo, para revisão, detalhamento e definição de prioridades.**

## 1. Visão

Uma única plataforma institucional do IEB para o ciclo completo de projetos socioambientais — **planejar → captar → executar → monitorar → avaliar → prestar contas** — integrada aos **acervos institucionais** (mídia e geográfico) e, em médio prazo, servida por **IA local** para análises e respostas às perguntas de gestão.

Não é o terralab absorvendo o Veredas nem o contrário: é uma terceira geração, desenhada a partir do que cada experiência provou funcionar.

### O que cada experiência ensina

| Lição | Origem |
|---|---|
| Modelo de dados normalizado, testes, segurança auditada, infra própria | terralab-ieb |
| Registro de campo com rascunho, fotos, listas de presença, soft-delete | terralab-ieb |
| Indicadores parametrizados por financiador (multi-doador desde o design) | terralab-ieb |
| Ciclo de subvenção completo: edital → seleção → contrato → parcelas → prestação de contas | Veredas |
| Relatórios a doador que amarram relatos narrativos + lançamentos financeiros | Veredas |
| Onboarding por convite (inclusive em massa), perfis de acesso por papel | Veredas |
| Salvaguardas socioambientais com planos de mitigação | Veredas |
| UX de dashboards e mapas que a equipe de fato usa | Veredas |

### Princípios de design

1. **Cadastro único, papéis múltiplos** — pessoa, organização e território existem uma só vez; o que varia é o papel em cada contexto.
2. **Multi-programa e multi-doador por construção** — Danida, CEPF e futuros financiadores são configuração, não código.
3. **Plano separado de execução** — planejado e realizado nunca se misturam; a comparação entre os dois É o monitoramento.
4. **Auditabilidade** — quem alterou o quê, quando; soft-delete universal.
5. **Módulos acoplados por dados, não por código** — adoção gradual por equipe/programa.
6. **Proteção de dados e soberania como princípio, não como remendo** *(novo — da avaliação)* — origem étnica é dado sensível (LGPD art. 5º, II; regime do art. 11); classificação de dados, base legal, minimização e controle de acesso entram no design desde o núcleo; dados sensíveis de comunidades não saem da infraestrutura do IEB (fundamento da trilha de LLM local, seção 7).
7. **Governança do dado como pré-requisito, não decisão paralela** *(novo)* — cada cadastro e cada termo do glossário tem dono institucional definido antes da migração (F1).

## 2. Governança da iniciativa

### Núcleo (grupo pequeno e permanente)

Composição: **coordenação institucional + equipe que integra as iniciativas terralab e Veredas**. É o grupo que:

- conduz a descrição dos elementos (fichas, glossário, mapa de relações) para melhor planejar as etapas de desenvolvimento e as funcionalidades;
- decide prioridades e faz os go/no-go de cada fase;
- arbitra a governança do dado (dono por termo/cadastro);
- leva este plano às oficinas de avaliação (Etapa 0) e consolida as revisões.

### Pessoas focais (rede de consulta)

A definir na Etapa 0: uma pessoa focal por área/programa (Danida, CEPF, administrativo/financeiro, comunicação, geo) — consultadas nas oficinas temáticas e nos levantamentos, sem carga permanente. Regra: o núcleo descreve e propõe; as focais validam com conhecimento de operação.

## 3. Etapa 0 — Encaminhamentos imediatos (T3/2026, com datas)

O primeiro movimento é **avaliar este próprio plano com as pessoas** — antes de qualquer execução técnica.

| # | Encaminhamento | Responsável | Produto | Quando |
|---|---|---|---|---|
| 0.1 | **Oficinas de avaliação do plano** com o núcleo: revisão, detalhamento, definição de prioridades e planejamento das ações | Núcleo | Plano v4 validado + backlog priorizado | Jul–Ago/2026 |
| 0.2 | **Definir pessoas focais** da instituição para consulta (por programa/área) | Coordenação | Lista de focais com papel e disponibilidade | Jul/2026 |
| 0.3 | **Levantar a ferramenta de gestão financeira**: capacidades de integração (API? exportações? webhooks? modelo de dados?), contrato/fornecedor, e "outros elementos que terá a somar" | Núcleo + adm/financeiro | Ficha da ferramenta financeira → insumo de M5 | Jul–Ago/2026 |
| 0.4 | **Inventariar demais acervos e ferramentas existentes** no IEB (planilhas operacionais, drives, bases paralelas, instância GeoNode, sistemas de RH/contratos etc.) | Núcleo + focais | Inventário: o que existe, quem usa, o que contém, destino proposto (integra / conecta / aposenta) | Ago/2026 |
| 0.5 | **Verificar demandas da comunicação quanto ao acervo de mídia**: volumes, formatos, fluxo de upload, tags necessárias, usos (site, relatórios, redes) | Núcleo + comunicação | Requisitos do acervo de mídia → insumo da seção 5 | Ago/2026 |
| 0.6 | **Levantar configurações do servidor local** existente (CPU/RAM/GPU/storage/rede) para avaliar a viabilidade da trilha de IA local | Devs | Ficha do servidor → insumo da seção 7 (avaliação em médio prazo) | Ago/2026 |
| 0.7 | **Abrir o planejamento do acervo geográfico**: avaliar GeoNode (instância que rodava como acervo geo institucional) × caminhos alternativos | Núcleo + focal geo | Nota de decisão com opções e recomendação | Set/2026 |

Critério de saída da Etapa 0: plano revisado nas oficinas, focais definidas, e os quatro levantamentos (financeira, acervos, mídia, servidor) documentados.

## 4. Etapa 1 — Detalhamento por engenharia do conhecimento (T3–T4/2026, com datas)

Método da [avaliação v2, Parte C](avaliacao-plano-e-graphrag.md) — o núcleo conduz, as focais participam das oficinas:

| Passo | O quê | Artefato |
|---|---|---|
| 1.0 Preparação (devs) | `graph_models` no Django; profiling das 21 coleções Mongo; glossário e fichas rascunhados com apoio de LLM | ER automático, profiling, glossário v0, fichas v0 |
| 1.1 Oficinas de abertura (por equipe) | **Card sorting** das entidades (testa empiricamente a hipótese de módulos); revisão do glossário com **dono por termo** | Glossário v1 governado |
| 1.2 Oficinas temáticas (núcleo primeiro) | Fichas por elemento (definição institucional, **conhecimento tácito associado**, qualidade do dado atual); **laddering** nos pontos de julgamento (avaliação de edital, qualidade de relato, elegibilidade) | Fichas v1 |
| 1.3 Consolidação | Mapa de entidades e relações em YAML + Mermaid, versionado no repo; relações caracterizadas (natureza, cardinalidade, temporalidade, obrigatoriedade, dono) | `mapa-entidades.yaml` |
| 1.4 Perguntas de competência | 30–60 perguntas reais de gestão, priorizadas; SQL-ouro para as ~20 prioritárias | `competency-questions.md` (**futuro conjunto de teste do text-to-SQL**) |
| 1.5 Teste da arquitetura | Traçar cada CQ no mapa; **walkthrough** de 3–5 projetos reais; confrontar com o card sorting; registrar rearranjos como ADRs | Mapa v2 + ADRs |

Ponto crítico capturado pela avaliação: a oficina de detalhamento é a janela (talvez única, com esforço já orçado) para **elicitar o conhecimento tácito** da equipe — "como avaliar um edital" está na cabeça das pessoas, não no código, e é risco de bus factor institucional.

## 5. Arquitetura de módulos (hipótese a testar na Etapa 1)

Núcleo transversal + módulos funcionais + **acervos institucionais** (novidade da v3):

```
┌──────────────────────────────────────────────────────────────┐
│  NÚCLEO: Cadastros institucionais                             │
│  Pessoas · Organizações · Territórios (PostGIS) · Doadores    │
│  Identidade/SSO · Perfis e papéis · Auditoria · Class. dados  │
├──────────────┬──────────────┬───────────────┬────────────────┤
│ M1 Projetos  │ M2 Equipes   │ M3 Parcerias  │ M4 M&A         │
│ ciclo de vida│ alocação     │ acordos,      │ indicadores,   │
│ plano de     │ papéis por   │ convênios,    │ metas, coleta, │
│ trabalho,    │ projeto,     │ redes, editais│ relatos, pai-  │
│ atividades,  │ convites,    │ e seleção de  │ néis, relatóri-│
│ eventos,     │ formações    │ beneficiários │ os a doador    │
│ salvaguardas │              │               │                │
├──────────────┴──────────────┴───────────────┴────────────────┤
│ ACERVOS INSTITUCIONAIS (transversais, novidade v3)            │
│ A1 Mídia: upload com tags de relação (projeto, atividade,     │
│    território, programa, institucional…) + visualização       │
│ A2 Geográfico: camadas institucionais (decisão GeoNode ×      │
│    alternativas em aberto — encaminhamento 0.7)               │
├───────────────────────────────────────────────────────────────┤
│ M5 FINANCEIRO — integração com a ferramenta institucional     │
│ existente (forma a avaliar: API ou outra — insumo 0.3)        │
├───────────────────────────────────────────────────────────────┤
│ TRILHA IA (médio prazo): text-to-SQL + pgvector + LLM local   │
│ no servidor institucional (seção 7)                           │
└───────────────────────────────────────────────────────────────┘
```

### A1 — Acervo de mídia institucional

Fotos e vídeos como **acervo institucional único**, não como anexos dispersos: cada upload carrega **tags/atributos de relação** — projeto, atividade, território, programa, ou institucional — que funcionam como filtros. A plataforma ganha uma área de **visualização do acervo** (navegação por filtro, busca). As fotos de relatos de atividade (que já existem nos dois sistemas) passam a ser entradas do acervo com as relações preenchidas automaticamente. Requisitos detalhados vêm do levantamento com a comunicação (0.5); decisões de armazenamento (volume próprio × Google Drive já integrado no Veredas × objeto/S3) ficam para depois do levantamento.

### A2 — Acervo geográfico institucional

Os elementos geográficos hoje no terralab-ieb (TIs, aldeias, UCs, áreas — PostGIS) evoluem para acervo institucional com o mesmo princípio de tags de relação. **Planejamento ainda a abrir** (encaminhamento 0.7): o IEB rodava uma instância **GeoNode** como acervo geo institucional, mas há caminhos alternativos a avaliar — manter GeoNode como catálogo/publicação conectado ao PostGIS da plataforma; ou visualização própria na plataforma (o terralab nasceu justamente desacoplado do GeoNode); ou solução mista. Critérios: quem publica/consome camadas, necessidade de catálogo público, custo de manter mais um sistema.

### M1–M5

Definições mantidas da v2 (ver histórico git), com os **rearranjos prováveis apontados pela avaliação** a testar no card sorting e no teste de arquitetura:

- M2 pode ser absorvido pelo núcleo (papéis) + M1;
- um módulo **"Subvenções"** (edital → seleção → contrato → parcelas → prestação) pode emergir de M3 — é quase um produto de *regranting* próprio;
- salvaguardas podem migrar de M1 para M4 (ciclo operacional idêntico a M&A);
- M5 permanece **integração** com a ferramenta financeira existente (não construção), com forma definida a partir do levantamento 0.3.

## 6. Roadmap híbrido (datas no curto prazo, gatilhos no restante)

| Fase | Entrega | Quando / gatilho de entrada | Critério de saída (go/no-go) |
|---|---|---|---|
| **Etapa 0** | Encaminhamentos imediatos (seção 3) | **Jul–Set/2026** | Plano validado em oficina; focais definidas; 4 levantamentos documentados |
| **Etapa 1** | Detalhamento (seção 4) | **Set–Dez/2026** | Glossário governado; mapa v2; CQs com SQL-ouro; ADRs de arquitetura |
| **F0** | Infra e identidade únicas: Veredas no Docker/TLS, Mongo no compose, lembretes no Celery, SSO | Pode correr em paralelo à Etapa 1 | Veredas operando na infra unificada por 1 mês sem incidente |
| **F1** | Núcleo de cadastros no Postgres como fonte única; API para os dois sistemas; reconciliação de duplicados | Gatilho: Etapa 1 concluída + donos de cadastro definidos | Cadastros reconciliados; os dois sistemas consumindo via API |
| **F2** | Papéis por projeto, convites, acordos, editais/seleção (recorte conforme rearranjo da Etapa 1) | Gatilho: F1 estável | Módulo em uso real por 1 ciclo de convites/seleção |
| **F3** | Ciclo de vida de projetos unificado; migração dos projetos (desmontagem do mega-documento Mongo) | Gatilho: F2 + janela do calendário de relatórios dos doadores | Projetos dos dois sistemas no modelo comum, com origem marcada |
| **F4** | M&A unificado + acervo de mídia (A1) + pgvector/FTS + **piloto text-to-SQL (schema-only)** | Gatilho: F3 | 1 ciclo real de relatório a doador rodado na plataforma; benchmark de CQs operante |
| **F5** | Integração financeira (M5) + decisão do acervo geo (A2) + **decisão de IA local com base no benchmark** | Gatilho: F4 + levantamentos 0.3/0.7 | Forma de integração financeira em produção |

Regras de transição mantidas: nenhum sistema desligado antes do substituto operar em paralelo por um ciclo real de relatório; Veredas segue como front do CEPF até F4; dados históricos com origem marcada. Regra nova (da avaliação): **cada fase tem critério de saída explícito — se estourar, corta-se escopo, não qualidade**.

## 7. Trilha de IA — LLM local em médio prazo

O IEB **já possui um servidor local**; suas configurações serão levantadas na Etapa 0 (0.6) para avaliar a viabilidade — a avaliação em si é de **médio prazo**, sem pressa. Direção (detalhada na [avaliação v2, Parte D](avaliacao-plano-e-graphrag.md)):

- **Objetivo:** LLM local para análises e para responder às perguntas necessárias à gestão — text-to-SQL auditável sobre views curadas do Postgres + busca semântica (pgvector com embeddings locais), com a query sempre à mostra.
- **Por que local:** dados sensíveis de comunidades indígenas (LGPD, soberania — princípio de design nº 6) não saem da infraestrutura do IEB.
- **Caminho faseado:** durante F4, piloto com API comercial em modo *schema-only* (o modelo vê apenas schema + pergunta, nunca as linhas do banco); decisão de hardware/modelo **medida no benchmark das CQs** (as perguntas de competência da Etapa 1 são o conjunto de teste perpétuo); operação local plena pós-F5.
- **Referência de alvo (2026):** modelo classe 32B (família Qwen, forte em text-to-SQL e multilíngue) em GPU de 24–32 GB, servido por Ollama — a ficha do servidor local (0.6) dirá o que já se tem e o que faltaria.
- **GraphRAG:** não agora (veredicto mantido); reavaliar variante leve local só pós-F4, com gatilhos definidos.

**A costura do plano:** a Etapa 1 é o único investimento que serve simultaneamente ao modelo de dados, à governança do dado e à IA local — fazer o detalhamento bem-feito é o caminho crítico de tudo.

## 8. Decisões em aberto (para o IEB, não para a tecnologia)

1. **Acervo geográfico:** GeoNode mantido × visualização própria × misto (encaminhamento 0.7).
2. **Armazenamento do acervo de mídia:** volume próprio × Drive × objeto/S3 (após levantamento 0.5).
3. **Forma da integração financeira:** API × sincronização × outra (após levantamento 0.3).
4. **Front único ou fronts por público** (gestão interna × beneficiários externos).
5. **Nome e identidade da ferramenta** ("Veredas" tem reconhecimento interno).
6. **Recorte territorial comum para relatórios institucionais** (município? bioma?).
7. **Capacidade de desenvolvimento:** manter os dois mantenedores coordenados + revisão; se não, encolher escopo de F2–F4 antes de encolher qualidade.

## 9. Síntese

A v3 transforma o plano em processo: um **núcleo pequeno** (coordenação + equipe integradora terralab/Veredas) conduz, começando por **oficinas de avaliação deste próprio plano** e pelos **levantamentos imediatos** (ferramenta financeira, acervos e ferramentas existentes, demandas de mídia da comunicação, pessoas focais, servidor local). O detalhamento por engenharia do conhecimento (glossário governado, fichas com conhecimento tácito, mapa de relações, perguntas de competência) valida ou revisa a arquitetura — que agora inclui os **acervos institucionais de mídia e geográfico** como partes transversais da plataforma — e produz, de graça, o conjunto de teste da **IA local de médio prazo**. O financeiro permanece como integração com a ferramenta que o IEB já tem. Datas firmes só onde há controle (Etapas 0–1); do F1 em diante, gatilhos e critérios de saída.
