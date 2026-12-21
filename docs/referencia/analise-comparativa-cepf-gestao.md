> **Referência histórica, não normativa.** Decisões vigentes: `docs/conhecimento/INDEX.md`.

# Análise comparativa: terralab-ieb × app_cepf_gestao (Veredas)

> Data: 2026-07-02 · Base: código local do terralab-ieb + clone do [renatoeco/app_cepf_gestao](https://github.com/renatoeco/app_cepf_gestao)
>
> Documento complementar: [Plano da ferramenta institucional única](plano-ferramenta-institucional-unica.md)

## 1. Visão geral

| | terralab-ieb | app_cepf_gestao (Veredas - IEB) |
|---|---|---|
| **Propósito** | Gestão de dados de projetos com comunidades indígenas (IEB) | Gestão de subvenções CEPF: ciclos de investimento, editais, beneficiários (IEB) |
| **Framework** | Django 4.2 (MVT) | Streamlit multipage (~30 páginas) |
| **Banco** | PostgreSQL 15 + PostGIS | MongoDB (21 coleções) |
| **Código** | ~11,2 mil linhas (sem migrations), 55 migrations, 31 rotas, **214 testes** | ~48 mil linhas, **0 testes**, arquivos `sandbox.py` e `temp_*` no repo |
| **Autenticação** | django-allauth (sessões server-side, CSRF) | Própria: bcrypt + código por e-mail + convites (`st.session_state`) |
| **Arquivos** | Volume local / banco | Google Drive API (árvore de pastas por projeto) |
| **Assíncrono** | Celery + RabbitMQ + beat (infra pronta, ainda sem tasks) | Nenhum — lembretes disparados quando alguém abre o app |
| **Geo** | PostGIS/GDAL | geopandas + folium + geobr |
| **Documentos** | xhtml2pdf (PDF) | python-docx (recibos, relatórios), openpyxl |
| **Infra** | Docker Compose (6 serviços), Nginx, uWSGI, TLS/certbot automatizado | Sem containerização |

## 2. Arquitetura de dados — o contraste central

### 2.1 terralab-ieb: relacional normalizado

~70 models em 8 módulos temáticos (`models_projetos`, `models_indicadores`, `models_registros`, `models_movimento`, `models_areas`, `models_saude_educacao`, `models_produtos`, `models_resultados`). Características notáveis:

- **Hierarquia explícita:** `Programa → Projeto (com projeto_pai auto-referente) → Componente → Atividade → Subatividade`, com `unique_together` garantindo códigos únicos por nível.
- **`AtividadeRegistro`** (o coração operacional): ciclo de vida rascunho→finalizado, soft-delete (`deleted_at` + manager customizado `AtividadeRegistroAtivoManager`), fotos e listas de presença como models filhos, decisões de produto documentadas no código (D06, D08, A1 v2).
- **Identidade:** `MembroEquipe` liga 1:1 o `User` do Django à pessoa física (`Equipe`), permitindo derivar automaticamente o vínculo do usuário nos registros.
- **Indicadores por financiador:** `Indicador`/`Meta` com variantes `IndicadorFinanciador`/`MetaFinanciador` — o mesmo dado reportado com recortes distintos por doador (Danida em foco atual).

### 2.2 Veredas: documento denormalizado

O documento `projetos` no Mongo é um **mega-agregado**: embute `plano_trabalho` (com atividades), `financeiro` (orçamento, parcelas, lançamentos), `relatorios`, `indicadores`, `locais`, `eventos`, `salvaguardas`, `pesquisas`, `visitas`, `contatos`, `anotacoes`. Consequências:

- Leitura de um projeto inteiro é 1 query — ótimo para as telas de visão geral.
- Qualquer consulta transversal ("todas as atividades atrasadas de todos os projetos") exige varrer e desmontar documentos em Python (é exatamente o que `projeto_visao_geral.py` faz, iterando `ent.get("atividades", [])`).
- Integridade referencial é manual: vínculos por `codigo`, `sigla`, `id_organizacao` e `relatorio_numero` espalhados pelo código, sem constraint alguma.
- Coleções auxiliares normalizam só o periférico: `organizacoes`, `pessoas`, `doadores`, `editais`, `ciclos_investimento`, `kbas`, `corredores`, `direcoes_estrategicas`, `ufs_municipios` etc.

### 2.3 Mapeamento entidade a entidade

| Conceito | terralab-ieb | Veredas | Compatibilidade |
|---|---|---|---|
| Projeto | `Projeto` (FK programa, financiadores M2M, hierarquia) | doc `projetos` (código, sigla, edital, padrinho, org) | **Alta** — Veredas.projeto ≈ Projeto + Componente achatados |
| Atividade | `Atividade`/`Subatividade` (catálogo) + `AtividadeRegistro` (execução) | `plano_trabalho.atividades` embutidas, com status calculado | **Média** — Veredas mistura plano e execução no mesmo array |
| Indicadores | `Indicador`, `Meta`, `ProjetoIndicador`, variantes por financiador | coleção `indicadores` + `direcoes_estrategicas` (framework CEPF) | **Média** — mesma ideia, frameworks de doadores distintos (Danida × CEPF) |
| Financeiro | inexistente como módulo (foco em indicadores/registros) | módulo rico: orçamento por despesa (categoria, valor unitário, qtd), parcelas, lançamentos, aditivos, devoluções, cronograma | **Complementar** — Veredas tem o que o terralab não tem |
| Pessoas | `User`+`MembroEquipe`+`Equipe`, `Pessoas` (beneficiários) | doc `pessoas` único com `tipo_usuario` ∈ {admin, equipe, beneficiario, visitante} | **Média** — exige separar autenticação de cadastro |
| Organizações | `Organizacoes`, `Instituicao`, `OIsRegional/Local` | coleção `organizacoes` | **Alta** |
| Território | `TIs`, `Aldeia`, `UC`, `PA`, `Area` (geometrias PostGIS) | `kbas`, `corredores`, `ufs_municipios`, `locais` embutidos | **Baixa** — recortes territoriais distintos (TIs × KBAs), mas PostGIS comporta ambos |
| Salvaguardas | inexistente | módulo próprio (2,8 mil linhas): planos de mitigação, docx | **Complementar** |
| Relatórios a doador | PDFs via xhtml2pdf | maior módulo do app (9,8 mil linhas): relatórios numerados ligando relatos + lançamentos financeiros, geração docx | **Complementar** |

**Leitura estratégica:** a sobreposição real (cadastros, projetos, atividades, indicadores) é onde há redundância a eliminar; financeiro, salvaguardas e relatórios a doador são funcionalidades que **só o Veredas tem** e que o terralab provavelmente vai precisar — isso muda a integração de "absorver um app legado" para "trocar capacidades nos dois sentidos".

## 3. Autenticação, permissões e segurança

| Aspecto | terralab-ieb | Veredas |
|---|---|---|
| Sessão | Server-side (Django), CSRF, `@login_required` (40 usos), correções IDOR auditadas (PR #20, 26 testes) | `st.session_state` (memória do processo Streamlit; expira em refresh/restart, sem revogação) |
| Senhas | allauth (PBKDF2, fluxos padronizados de reset) | bcrypt correto, mas fluxo manual: código de 1 uso por e-mail via smtplib |
| Perfis | Grupos/permissões Django + vínculo MembroEquipe | `if tipo_usuario == "..."` espalhado (~33 ocorrências); menu montado por tipo no login |
| Onboarding | admin cria usuários | Sistema de convites com código, inclusive **convite em massa via planilha xlsx** — funcionalidade boa a preservar |
| Segredos | `.env` + `.env.example` documentado | `st.secrets` (secrets.toml) — ok, mas credenciais Google Drive com escopo amplo |
| Auditoria | `relatorio_acessos` não existe; signals | coleção `estatistica` + páginas de relatório de acessos/armazenamento |

O modelo de autorização do Veredas é o ponto mais frágil para dados sensíveis de beneficiários: a checagem de perfil é feita página a página em código de UI, sem camada central — um esquecimento expõe dados. No terralab esse risco foi tratado sistematicamente (W1 no STATUS.md).

## 4. Qualidade e manutenibilidade

- **Concentração de risco no Veredas:** 4 arquivos somam ~24 mil linhas (relatórios 9,8k, financeiro 5,6k, atividades 5,3k, salvaguardas 2,8k). São páginas Streamlit com lógica de negócio, acesso a dados e UI entrelaçados — qualquer migração exige extrair a lógica antes.
- **Acoplamento ao Mongo:** `db["..."]` aparece em praticamente todos os arquivos; não há camada de repositório. Único ponto central: `conectar_mongo_cepf_gestao()` em `funcoes_auxiliares.py` (1,7 mil linhas que misturam e-mail, Drive, docx, status e formatação de DataFrames).
- **Testabilidade:** terralab tem 214 testes e fluxo de PR com revisão (Greptile); Veredas não tem testes — comportamentos como `calcular_status_atividade` e o cronograma financeiro só estão especificados pelo próprio código.
- **Ironia útil:** o terralab tem Celery+RabbitMQ rodando **sem nenhuma task registrada**, enquanto o Veredas tem necessidade real de tasks (lembretes de eventos, envio de e-mail, sincronização Drive) sem infraestrutura. O encaixe é imediato.

## 5. Cenários de integração

### Cenário A — Interoperabilidade mínima (semanas)

API REST no Django (DRF) para cadastros compartilhados: `organizacoes`, `pessoas`, territórios, indicadores. Veredas passa a consumir/gravar via API nesses domínios; o resto continua no Mongo.

- Ganho: fim do cadastro duplicado de organizações e pessoas; terralab vira fonte canônica.
- Risco baixo; não toca nos 24 mil linhas críticos.
- Pré-requisito: reconciliar os dois cadastros de pessoas (o `pessoas` do Veredas mistura auth + perfil + papéis; decidir chave de correspondência — e-mail é o candidato natural).

### Cenário B — Infra e serviços compartilhados (1–2 meses)

1. Containerizar o Veredas e adicioná-lo ao compose do terralab, atrás do Nginx com TLS já resolvido (ex.: `veredas.iieb.org.br`).
2. Mover MongoDB para um serviço do compose (hoje a hospedagem do Mongo é externa ao repo).
3. Migrar `verificar_envio_lembrete_eventos` e envio de e-mails para tasks Celery no beat — resolve o problema estrutural de lembretes dependerem de acesso.
4. SSO: allauth como IdP (ou OIDC leve); Veredas valida sessão contra o Django e aposenta bcrypt+smtplib manual.

- Ganho: um servidor, um TLS, um backup, lembretes confiáveis, login único.
- Risco moderado; o código de negócio do Veredas permanece intacto.

### Cenário C — Convergência de dados (3–6 meses, decisão de plataforma)

Criar app Django `cepf` ao lado do app `ieb` e migrar as 21 coleções:

1. **Auditoria de schema primeiro:** documentos Mongo variam entre registros (campos opcionais, formatos de data BR em string — `parse_data_br` existe no código porque datas são texto). Rodar um profiling das coleções antes de desenhar models.
2. **Desmontar o mega-documento `projetos`** em: `ProjetoCEPF`, `PlanoTrabalho/AtividadeCEPF`, `Orcamento/Despesa/Parcela/Lancamento`, `RelatorioDoador`, `Salvaguarda/PlanoMitigacao`, `LocalProjeto` (PostGIS), `EventoProjeto`. Os vínculos implícitos por `codigo`/`relatorio_numero` viram FKs.
3. **Camada de compatibilidade:** manter o Streamlit funcionando lendo do Postgres (via API ou psycopg direto) enquanto páginas são migradas — evita big-bang.
4. **UI:** decidir por página, não em bloco. Candidatas a permanecer em Streamlit por muito tempo: mapa, dashboards. Candidatas a virar Django cedo: tudo que grava dado sensível (financeiro, pessoas, salvaguardas), pelo ganho de validação/permissão/auditoria.

- Ganho: um único modelo de dados, consultas transversais (hoje impossíveis), testes, integridade.
- Risco alto se feito de uma vez; viável se fatiado por módulo (ordem sugerida: cadastros → eventos/lembretes → atividades → financeiro → relatórios → salvaguardas).

### Cenário D — Reaproveitamento sem integração (contínuo)

Independente do caminho escolhido:

- **Veredas → terralab:** módulo financeiro (orçamento/parcelas/lançamentos) como referência de requisitos; geração de recibos docx com valor por extenso; integração Google Drive com árvore de pastas por projeto; convite em massa via xlsx; mapa folium/geobr.
- **terralab → Veredas:** padrão de soft-delete e rascunho/finalizado para relatos; disciplina de testes ao extrair funções de `funcoes_auxiliares.py`; correções de autorização centralizadas.

## 6. Riscos e pontos de atenção

- **Dados financeiros sem transação:** o Veredas grava parcelas/lançamentos no Mongo sem transações multi-documento; durante qualquer migração, congelar edição do módulo financeiro por janela curta.
- **Google Drive como sistema de arquivos de produção:** permissões por pasta são lógica de negócio (`add_permissao_drive`); mudança de storage exige mapear quem tem acesso a quê antes.
- **Datas como string BR no Mongo:** conversão para `DateField` vai encontrar lixo; prever relatório de inconsistências para correção manual.
- **`pessoas` polissêmico:** o mesmo documento é credencial, perfil e papel-em-projeto. No modelo canônico, separar em `User` (auth) + `Pessoa` (cadastro) + vínculos por projeto — igual ao padrão `User`/`MembroEquipe` já validado no terralab.
- **Frameworks de indicadores distintos:** Danida (terralab) × CEPF/direções estratégicas (Veredas). Não forçar unificação semântica; o padrão `IndicadorFinanciador` do terralab já foi desenhado exatamente para múltiplos doadores — CEPF entra como mais um financiador.
- **Capacidade de manutenção:** o Veredas aparenta ser mantido por um dev; qualquer plano que dependa de reescrita grande sem reforço de equipe tende a estagnar no meio. Fatiar é obrigatório.

## 7. Recomendação

Executar **A + B** já: API de cadastros compartilhados, Veredas na infra Docker/TLS do terralab, lembretes no Celery e SSO. São ganhos concretos, reversíveis e que não tocam nos 24 mil linhas de código crítico do Veredas.

Tratar **C** como decisão separada, tomada depois de A+B, com um piloto barato: migrar só `organizacoes`+`pessoas` para o Postgres e medir o esforço real de adaptar as páginas Streamlit. O resultado desse piloto diz se a convergência total compensa ou se o estado final desejável é "dois fronts, um banco de cadastros, infra única".

O argumento decisivo a favor da convergência eventual: financeiro, salvaguardas e relatórios a doador do Veredas são exatamente os módulos que faltam ao terralab. Integrar não é absorver um legado — é completar a plataforma.

O desdobramento desta análise em plano de uma ferramenta institucional única está em [plano-ferramenta-institucional-unica.md](plano-ferramenta-institucional-unica.md).

