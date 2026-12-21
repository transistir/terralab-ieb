> **Referência histórica, não normativa.** Decisões vigentes: `docs/conhecimento/INDEX.md`.

# Diagnóstico Técnico e Mapeamento do Banco de Dados (Fase 1)

> **Data de elaboração:** Novembro de 2026  
> **Base de análise:** Repositório `terralab-ieb` atualizado (commit `f7ea092` / PR #57 em `main`)  
> **Finalidade:** Servir como memória técnica e documento de apoio para a **Fase 1** da evolução da plataforma institucional de gestão, monitoramento e inteligência de projetos.  
> **Status:** Documento de diagnóstico e levantamento empírico. Todas as propostas e hipóteses aqui expostas dependem de validação prévia com o gestor do projeto.

---

## 1. Visão Geral e Contexto da Intervenção

O projeto **terralab-ieb** é uma aplicação web madura, em fase de testes e utilização operacional pelo Instituto Internacional de Educação do Brasil (IEB). Desenvolvida em **Django 4.2** com banco de dados **PostgreSQL/PostGIS**, a plataforma foi desenhada prioritariamente para o registro de atividades em campo, acompanhamento de metas físicas e consolidação de indicadores institucionais e de financiadores internacionais (com destaque para Danida).

Este documento realiza a radiografia técnica do estado atual do código e da estrutura de dados, incorporando criticamente os aprendizados dos estudos prévios arquivados na pasta `docs/` (`analise-comparativa-cepf-gestao.md`, `plano-ferramenta-institucional-unica.md` e `avaliacao-plano-e-graphrag.md`).

---

## 2. Diagnóstico da Arquitetura e Engenharia de Software

### 2.1. Stack Tecnológica e Infraestrutura
* **Backend:** Python 3.10+ / Django 4.2 LTS (arquitetura MVT com views orientadas a funções e formulários dinâmicos).
* **Banco de Dados:** PostgreSQL 15 com extensão espacial **PostGIS** habilitada.
* **Autenticação & Segurança:** `django-allauth`, sessões server-side protegidas contra CSRF, verificação de IDOR e decoradores `@login_required` auditados (PR #20).
* **Processamento Assíncrono:** Infraestrutura provisionada com Celery + RabbitMQ + Celery Beat (pronta para agendamento de tarefas pesadas e notificações).
* **Infraestrutura e Deploy:**
  * Docker Compose (serviços desacoplados: web/uWSGI, db, redis/rabbitmq, celery, nginx, certbot).
  * TLS automatizado com renovação via Certbot e bootstrap com fail-safe.
  * **CI/CD Automatizado:** Pipeline em GitHub Actions (`.github/workflows/deploy-producao.yml`, incorporado no PR #56) com validação de `.env`, pinagem de commit por SHA, healthchecks com retry e rotina de rollback automático em caso de falha.

### 2.2. Modularização do Código (Refactoring Recente)
Em conformidade com a diretriz do repositório de manter arquivos com menos de 400 linhas, o código passou recentemente por uma reorganização estrutural:
1. **Modelos:** `src/ieb/models.py` funciona como uma fachada de reexportação limpa, dividida em 8 submódulos temáticos (`models_projetos`, `models_registros`, `models_indicadores`, `models_areas`, `models_movimento`, `models_resultados`, `models_produtos`, `models_saude_educacao`).
2. **Views:** `src/ieb/views/` foi decomposto em fachada (`__init__.py`), submódulos de formulário (`atividade_form.py`, `atividade_config.py`, `atividade_indicadores.py`, `atividade_edicao.py`) e dashboards (`dashboard_danida.py`, `dashboard_monitoramento.py`, `dashboard_apresentacao.py`).
3. **Suíte de Testes:** Mais de 214 testes automatizados organizados em arquivos temáticos na pasta `tests/` (`test_identidade.py`, `test_seguranca.py`, `test_visibilidade.py`, `test_indicadores_*.py`, etc.), garantindo alta cobertura sobre o ciclo de vida dos registros e cálculo de indicadores.

---

## 3. Mapeamento Profundo do Banco de Dados

O banco de dados relacional é o ativo mais valioso e estável do projeto. Sua modelagem combina normalização estrita na hierarquia institucional com um padrão desacoplado de "modelos satélites" para coleta de resultados.

```mermaid
classDiagram
    direction TB

    class Programa {
        +string sigla (unique)
        +string nome
        +bool ativo
    }

    class Projeto {
        +string nome
        +string nome_fant
        +Projeto projeto_pai (self-FK)
    }

    class Componente {
        +string codigo
        +string nome
    }

    class Atividade {
        +string codigo
        +string nome
    }

    class Subatividade {
        +string codigo
        +string nome
    }

    class AtividadeRegistro {
        +status: rascunho | finalizado
        +date data_inicio
        +date data_final
        +string local
        +datetime deleted_at
    }

    class Indicador {
        +string codigo
        +string nome
        +string tipo
        +desagregações (bools)
    }

    class IndicadorFinanciador {
        +string codigo
        +string nome
        +Indicador equivalente_ieb
    }

    class Meta {
        +float base
        +float meta
        +date data
        +realizado (prop)
    }

    class SatelitesResultado {
        <<abstract/satellite>>
        +Pessoas
        +Organizacoes
        +Area / AreasProtegidas
        +Planos / Produtos
        +Evento / Rede / Fundo
    }

    Programa "0..*" -- "0..*" Projeto : agrupa
    Projeto "0..1" <-- "0..*" Projeto : subprojetos
    Projeto "1" --> "0..*" Componente : divide-se em
    Componente "1" --> "0..*" Atividade : compõe
    Atividade "1" --> "0..*" Subatividade : detalha-se em
    Atividade "1" --> "0..*" Meta : pactua
    Atividade "1" --> "0..*" AtividadeRegistro : executa
    Indicador "1" <-- "0..*" Meta : afere
    Indicador "1" <-- "0..1" IndicadorFinanciador : mapeia
    AtividadeRegistro "1" --> "0..*" SatelitesResultado : registra dados em
    Indicador "0..1" <-- SatelitesResultado : aponta (XOR)
    IndicadorFinanciador "0..1" <-- SatelitesResultado : aponta (XOR)
```

### 3.1. Hierarquia de Projetos e Planejamento
A estrutura de planejamento segue um rigoroso encadeamento de integridade relacional com chaves compostas exclusivas (`unique_together`):
* **`Programa`**: Categoria de alto nível (estratégica) que agrupa projetos transversais (ex: Danida, Povos Indígenas).
* **`Projeto`**: Entidade central de gestão. Suporta hierarquia recursiva (`projeto_pai = models.ForeignKey('self')`), permitindo modelar grandes contratos institucionais e seus subprojetos específicos. Relaciona-se com `Financiador` (M2M) e `Programa` (M2M).
* **`Componente`**: Subdivisão do projeto (`unique_together = ('projeto', 'codigo')`).
* **`Atividade`**: Ação do catálogo planejado (`unique_together = ('componente', 'codigo')`).
* **`Subatividade`**: Detalhamento operacional da atividade (`unique_together = ('atividade', 'codigo')`).

### 3.2. Ciclo de Vida da Execução: `AtividadeRegistro`
O modelo `AtividadeRegistro` representa o fato ocorrido no território. Características arquiteturais:
* **Estados (`status`):**
  * `rascunho`: Permite salvar a atividade em progresso pela equipe de campo sem travar validações rígidas de datas e preenchimento (comportamento da v2/A1).
  * `finalizado`: Estado congelado para apuração oficial de indicadores e auditoria.
* **Exclusão Lógica (*Soft-Delete*):** Campo `deleted_at` com indexação em banco e um manager padrão customizado (`AtividadeRegistroAtivoManager`) que oculta registros deletados das queries operacionais sem perda de histórico.
* **Autoria e Vínculo Institucional:**
  * `usuario`: FK para `User` do Django (quem digitou o registro).
  * `equipe_projeto`: Derivado automaticamente via `MembroEquipe` (vínculo 1:1 entre `User` e `Equipe`), garantindo que o autor responda pela instituição correta.
  * `equipe_adicional`: Relação M2M permitindo registrar co-autores e parceiros presentes na ação.
* **Evidências de Campo:**
  * `AtividadeRegistroFoto`: Anexo de imagens com geração automática e assíncrona de miniaturas (`thumbnails/`) redimensionadas em 300x300 via Pillow.
  * `AtividadeRegistroListaPresenca`: Arquivos digitais comprobatórios de listas de presença, com flag `sem_controle_lista` para atividades onde o controle nominal não foi aplicável (decisão D08).

### 3.3. Padrão Arquitetural de Satélites de Indicadores
Para evitar uma tabela única gigantesca e com dezenas de colunas nulas, o `terralab-ieb` utiliza o padrão de **Modelos Satélites**. 
Cada tipo de indicador gera registros em sua respectiva tabela satélite:

| Tipo de Indicador | Modelo Satélite | Campo Agregado Principal | Regras e Particularidades |
| :--- | :--- | :--- | :--- |
| **Pessoas** | `Pessoas` | `total_pessoas` | Desagregações por gênero (`homens`, `mulheres`), juventude, povos tradicionais (`pct_indigenas`, `pct_quilombolas`, `pct_extrativistas`) e servidores públicos. Possui `CheckConstraints` estritas garantindo que as desagregações não superem o total. |
| **Organizações** | `Organizacoes` | `total_organizacoes` | Contagem e caracterização de instituições participantes (sociedade civil, indígena, extrativista, governo). |
| **Áreas** | `Area` | `total_ha` | Suporta dois modos: **Restrito** (declaração manual de hectares) e **Direto/Indireto** (seleção M2M de TIs, UCs, PAs ou TUCs com cálculo automático da área poligonal somada). |
| **Áreas Protegidas** | `AreasProtegidas` | `total` (unidades) | Contabilização da quantidade de territórios protegidos abrangidos pela ação. |
| **Planos** | `Planos` | `score` ponderado | Avaliação qualitativa do amadurecimento de planos de gestão (pontuação de 1 a 5: em desenvolvimento $\rightarrow$ implementado). |
| **Produtos e Parcerias**| `Produtos`, `Parcerias` | `total_produtos`, `total_parcerias` | Registro de publicações, cartilhas, relatórios técnicos e acordos firmados. |
| **Financeiro Mobilizado**| `Mobilizados` | `valor_mobilizado` (R$) | Montante de recursos financeiros alavancados pela ação. |
| **Outros Satélites** | `Evento`, `Rede`, `Fundo`, `Leis` | Campos específicos | Satélites para fóruns, instâncias de governança, fundos comunitários e marcos legais/PGTAs. |

#### A Garantia de Integridade dos Satélites (`_satellite_constraints`):
Todos os modelos satélites herdam a função utilitária `_satellite_constraints`, que impõe duas regras matemáticas no banco:
1. **Exclusividade de Financiador (XOR):** O resultado deve estar associado a um `Indicador` institucional do IEB OU a um `IndicadorFinanciador`, nunca a ambos no mesmo registro satélite (`CheckConstraint: ~Q(indicador__isnull=False, indicador_financiador__isnull=False)`).
2. **Unicidade por Atividade:** Um mesmo `AtividadeRegistro` não pode ter dois lançamentos para o mesmo indicador (`UniqueConstraint`).

### 3.4. A Dimensão Territorial e Geoespacial (PostGIS)
* O modelo `TIs` (Terras Indígenas) possui o campo `geom = models.MultiPolygonField(srid=4674)`, utilizando o padrão cartográfico oficial brasileiro (**SIRGAS 2000**).
* Recentemente (PR #38 / migrations 0052–0055), foi realizada uma rigorosa rotina de deduplicação de nomes de TIs e ingestão de geometrias via GeoJSON oficial, viabilizando o cálculo espacial nativo de sobreposição territorial.
* Outros territórios (`UC` - Unidades de Conservação, `PA` - Assentamentos, `TUC` - Territórios de Uso Comum) possuem dados tabulares de área e estão prontos para receberem camadas geométricas similares.

---

## 4. Análise Crítica: Forças, Fragilidades e Lacunas Estruturais

A partir da análise do código e do cotejamento com as reflexões arquivadas em `docs/`, identificamos os seguintes pontos:

### 4.1. Principais Forças da Implementação Atual
1. **Solidez e Consistência Relacional:** O modelo de dados não recorre a "tabelas soltas" nem dados desestruturados em strings JSON sem validação. Toda a integridade é assegurada por FKs e constraints no PostgreSQL.
2. **Separação Explícita entre Planejado e Executado:** A comparação entre `Meta` (pactuada no projeto) e `AtividadeRegistro` (executada em campo) ocorre por agregação em tempo real, evitando distorções históricas.
3. **Multi-Financiador no DNA do Sistema:** A separação entre `Indicador` e `IndicadorFinanciador` com mapeamento de equivalência (`equivalente_ieb`) permite atender exigências de auditoria de múltiplos doadores sem reescrever o sistema.
4. **Resiliência de Registro de Campo:** O fluxo de rascunhos e tolerância a preenchimento gradual reconhece a realidade da coleta de dados em regiões remotas da Amazônia e do Cerrado.

### 4.2. Fragilidades e Lacunas Frente à Visão Institucional Ampla

```mermaid
flowchart LR
    subgraph S1["Núcleo terralab-ieb (Atual)"]
        AR["Atividades & Campo"]
        IND["Indicadores & Metas"]
        GEO["TIs & Território (PostGIS)"]
    end

    subgraph S2["Lacunas Críticas Institucionais"]
        FIN["Gestão Financeira & Subvenções<br/>(Presente no Veredas)"]
        DOC["Acervos & Documentos Narrativos<br/>(Prestação de contas)"]
        COLAB["Camada de Consulta Diária<br/>(Equipes e Gestores)"]
        PRIV["Governança de Dados Sensíveis<br/>(LGPD / Povos Indígenas)"]
    end

    S1 -.->|Precisa Integrar| FIN
    S1 -.->|Precisa Estruturar| DOC
    S1 -.->|Precisa Alimentar| COLAB
    S1 -.->|Precisa Reforçar| PRIV
```

1. **Ausência da Dimensão Financeira e de Subvenções (*Regranting*):**
   * Enquanto o sistema parceiro Veredas/CEPF (analisado em `docs/analise-comparativa-cepf-gestao.md`) possui controle profundo de orçamentos, parcelas, aditivos, contrapartidas e prestações de contas, o `terralab-ieb` não possui tabelas financeiras de execução orçamentária.
   * *Diagnóstico:* Conectar ou incorporar a camada de projetos ao financeiro é indispensável para uma plataforma institucional completa.
2. **Dados Sensíveis e Proteção à Privacidade (LGPD):**
   * O modelo `Indigena` armazena dados de alta sensibilidade legal e institucional: etnia, aldeia, CPF, RG e data de nascimento.
   * Pelo Art. 5º, II da LGPD, a origem étnica é **dado pessoal sensível**. Atualmente, esses dados residem em texto claro no banco relacional. Qualquer ampliação para parceiros externos ou integração com ferramentas de visualização (como Anytype ou Dashboards públicos) exigirá controle estrito de mascaramento e perfis de permissão.
3. **Experiência de Uso e Circulação Interna da Informação:**
   * A interface do sistema foi construída prioritariamente para o momento de **inserção de dados** (formulários longos de campo).
   * A equipe institucional e os coordenadores sentem falta de uma visão rápida, contextual e conectada (ex: *"ao clicar em uma Terra Indígena, ver todos os projetos, parceiros, reuniões e pendências ativas"*). A tentativa de usar o Anytype surge justamente como resposta a essa lacuna de visualização prática.

---

## 5. Diretrizes Preliminares para Subsidiar as Próximas Fases

### 5.1. Para o Consultor de Dashboards (Fase 2)
1. **Regra de Ouro da Consulta:** Todas as métricas para dashboards devem filtrar obrigatoriamente:
   `status = AtividadeRegistro.STATUS_FINALIZADO` e `deleted_at__isnull = True`. Rascunhos e registros em lixeira nunca devem entrar no cômputo de progresso.
2. **Aproveitamento das Views Existentes:** O módulo `src/ieb/views/dashboard_danida.py` já possui as agregações consolidadas de metas e execução por tipo de indicador. O consultor não deve recriar queries SQL do zero sem antes padronizar as regras com essa base.
3. **Mapeamento de Indicadores Equivalentes:** Quando um painel for exibir indicadores globais do IEB, deve considerar as somas dos indicadores próprios somadas aos lançamentos de `IndicadorFinanciador` que apontam para o `equivalente_ieb`.

### 5.2. Para a Integração com Anytype (Fase 3)
1. **Sentido Unidirecional (PostgreSQL $\rightarrow$ Anytype):** O PostgreSQL permanece como a fonte transacional única e canônica. O Anytype deve ser explorado estritamente como interface de consulta, catálogo pessoal e síntese para reuniões, via scripts de exportação/sincronização de leitura.
2. **Filtro de Dados Sensíveis:** Nenhuma informação individualizada de pessoas físicas (`CPF`, `RG`, nomes de beneficiários indígenas) deve ser sincronizada para espaços de terceiros ou dispositivos pessoais sem anonimização.

---

## 6. Questões Estratégicas e Decisórias para a Próxima Etapa

Para subsidiar a transição para a **Fase 2 (Dashboards e Monitoramento)**, destacam-se as seguintes perguntas prioritárias:

1. **Prioridade do Módulo Financeiro:** A plataforma deve priorizar primeiro a integração com a execução física (atividades/metas) ou já devemos prever na modelagem o vínculo com contratos, orçamentos e parcelas financeiras?
2. **Regras de Visualização dos Dashboards:** O consultor de dashboards terá acesso direto como usuário do banco de dados (leitura em schema/views dedicadas) ou desenvolverá os painéis integrados dentro da própria interface do Django?
3. **Padrão de Territorialidade:** Além das Terras Indígenas (que já possuem polígonos no PostGIS), quais outros territórios (UCs, municípios, bacias hidrográficas) são prioritários para a primeira onda de análises espaciais?

