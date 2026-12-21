# Fase 1 — Diagnóstico Técnico Consolidado e Decisões

> **Data:** 12 de novembro de 2026
> **Base analisada:** `main` em `f7ea092` (16/09/2026), idêntica a `develop`
> **Método:** leitura integral de modelos, signals, fluxo de gravação de indicadores, dashboards, permissões, migrations e histórico git. Nenhum arquivo de código foi alterado. O banco não foi consultado (Docker local desligado e sem dados).
> **Documento de partida:** [docs/referencia/fase1-diagnostico-tecnico-e-banco-de-dados.md](../referencia/fase1-diagnostico-tecnico-e-banco-de-dados.md), confirmado e corrigido onde indicado na seção 4.
> **Status:** decisões da seção 5 validadas pelo gestor em 12/11/2026. Serve de insumo para o plano da Fase 2.

---

## 1. Estágio atual do repositório

### 1.1. Versão e ritmo
- Último merge em `main`: PR #57 (16/09/2026). Nenhum commit nos dois meses seguintes.
- `develop` e `main` estão sincronizadas.
- Branch `feature/ieb-51-pessoas-todas-atividades` tem 1 commit fora de `main` (05/08/2026), sem PR.
- `STATUS.md` está desatualizado (junho de 2026) e não reflete o estado real.

### 1.2. Modularização (concluída)
- Modelos: fachada `models.py` + 8 submódulos (`models_movimento`, `models_projetos`, `models_indicadores`, `models_registros`, `models_areas`, `models_resultados`, `models_produtos`, `models_saude_educacao`) + `models_utils`.
- Views: pacote `views/` com 25 arquivos (formulário, configuração, parse e criação de indicadores, edição, status, detalhe, dashboards, ajax, entidades, helpers).
- Testes: 214 testes em 24 arquivos temáticos.
- Nenhum arquivo acima de 400 linhas (maior: `admin.py`, 386).

### 1.3. Funcionalidades consolidadas
- Formulário v2 com ciclo rascunho → finalizar → reabrir → descartar (soft-delete).
- Autoria (`usuario`) e vínculo institucional derivado (`MembroEquipe` → `EquipeProjeto`), equipe adicional M2M.
- Visibilidade por equipe e helpers de permissão por ação (`utils/permissoes.py`).
- Anexos: fotos com miniatura e listas de presença; flag `sem_controle_lista`.
- 14 tipos de indicador (IEB e de financiador) com satélites e constraints.
- Terras Indígenas com geometria (`MultiPolygonField`, SRID 4674), deduplicadas e carregadas por GeoJSON.
- Deploy automático (GitHub Actions) com validação de `.env`, pin por SHA, healthcheck e rollback.

### 1.4. Funcionalidades parciais
- Dashboards (`dash_danida`, `monitoramento_registros`, `monitoramento_metas`): protótipos. `dashboard_danida.py` contém `TODO` explícito de N+1 e os problemas da seção 3.
- Formulário v1 (`atividade_registro/`) e rota `teste_parcerias/` continuam ativos ao lado do v2. **Decisão: v1 será aposentado.**
- Somente `TIs` tem geometria; `UC`, `PA` e `TUC` têm apenas nome e área.

### 1.5. Dependências em aberto
- Não há API (sem Django REST Framework). Saídas de dados: HTML e admin.
- Celery, RabbitMQ e Beat estão provisionados, mas **não existe nenhuma task** no código. As miniaturas são geradas de forma síncrona em `AtividadeRegistroFoto.save()`.
- `django.contrib.gis` está ativo, mas nenhuma view usa consulta espacial.

---

## 2. Mapa do banco de dados

### 2.1. Hierarquia de planejamento
`Programa (M2M) ← Projeto (self-FK projeto_pai; M2M Financiador) → Componente → Atividade → Subatividade`

Unicidade composta em cada nível (`projeto+codigo`, `componente+codigo`, `atividade+codigo`). `Projeto` tem apenas `nome`, `nome_fant`, programas, financiadores e pai: não há vigência, valor, status ou responsável.

### 2.2. Execução
`AtividadeRegistro` guarda FKs redundantes para `projeto`, `componente` e `atividade` (os dois últimos opcionais no rascunho), `subatividade` + `subatividade_outro`, `equipe_projeto`, `equipe_adicional`, datas, textos narrativos (255 caracteres), `local` (texto), `status`, `finalizado_em`, `deleted_at`. Manager padrão oculta deletados; `all_objects` expõe tudo.

### 2.3. Indicadores e metas
- `Indicador` e `IndicadorFinanciador`: mesmo esquema (tipo + ~27 booleanos de desagregação). O segundo tem `financiador` e `equivalente_ieb`.
- `ProjetoIndicador` e `ProjetoIndicadorFin`: habilitam indicadores por projeto.
- `Meta` (atividade × indicador IEB) e `MetaFinanciador` (atividade × indicador de financiador): `base`, `meta`, `data`, `data_inicio` opcional. Cálculo de `realizado` em propriedade Python com `SUM_MAP` por tipo; `Meta` soma também os indicadores de financiador equivalentes.
- `FocoAtividadeConfig`: foco padrão por atividade (fallback `soc_civil`).

### 2.4. Satélites de resultado (14)
`Pessoas`, `Organizacoes`, `Area`, `AreasProtegidas`, `Evento`, `Rede`, `PequenoProjeto`, `Fundo`, `Planos`, `Parcerias`, `Produtos`, `Contratos`, `Leis`, `Mobilizados`, além de `AtividadeRegistroModelo` (sem tipo em `INDICADOR_TIPO_CHOICES`).

Todos compartilham `_satellite_constraints`: XOR entre `indicador` e `indicador_financiador`; unicidade `(atividade_registro, indicador)` e `(atividade_registro, indicador_financiador)`. Ambas as FKs são `SET_NULL`. Agregados (`total_*`) são recalculados por signals `m2m_changed` ou diretamente na view de criação.

Catálogos ligados: `Plano` (+ `PlanoHistorico`), `Lei` (+ `LeiHistorico`), `Parceria`, `Produto`, `Contrato`, `Modelo`.

### 2.5. Território
- `TIs`: `nome` único, `area`, `fase`, `etnia`, `municipio`, `uf`, `modalidade`, `regiao` (texto: "SULAM", "RR"), `geom`.
- `UC`, `PA`, `TUC`: `nome`, `area`. Sem unicidade, sem código oficial, sem geometria.
- Vínculos de planejamento: `ProjetoTI`, `AtividadeTI`, `ProjetoOI`, `AtividadeOILocal`, `AtividadeOIRegional`, `AtividadeAreaTematica`.

### 2.6. Domínio indígena e política pública (sem views, só admin)
`OIsRegional`, `OIsLocal`, `OIRegLoc`, `Aldeia`, `Indigena` (nome, etnia, gênero, CPF, RG, nascimento), `FormacaoIndigena`, `IGATI`, `TIsIGATI`, `CR`, `CTL`, `DSEI`, `Posto`, `Casai`, `Polo`, `AIS`, `Escola`, `Professores`. **Sem dados em produção** (informação do gestor).

### 2.7. Pessoas e organizações
`Instituicao`, `Equipe` (nome, cargo, **CPF em texto**), `MembroEquipe` (User 1:1 Equipe), `EquipeProjeto`, `Financiador`. "Organização" aparece em cinco tabelas sem ligação entre si: `Instituicao`, `OIsLocal`, `OIsRegional`, `Parceria`, `Financiador`.

---

## 3. Fragilidades identificadas

### 3.1. Que afetam a exatidão dos números

| # | Problema | Onde | Efeito |
|---|---|---|---|
| F1 | `Planos.save()` propaga `situacao_nova` para `Plano.situacao` em qualquer gravação, inclusive rascunho. Cada edição apaga e recria os satélites, perdendo a `situacao_anterior` original. Descartar o rascunho não reverte. | `models_produtos.py` (`Planos.save`), `views/atividade_indicadores_process.py` (`_salvar_indicadores`) | Catálogo de planos alterado por dados não finalizados. **Contraria a decisão [D3](../conhecimento/decisoes/D3-planos-e-rascunho.md).** |
| F2 | Parser ignora tipo `planos` quando o indicador é de financiador. `Meta` conta registros de plano; `MetaFinanciador` usa score da última situação, sem filtrar finalizado nem período. | `views/atividade_indicadores_parse.py`, `models_indicadores.py` | Planos de financiador nunca gravados; regras de cálculo divergentes. |
| F3 | Indicador virtual de Pessoas (`id -999`) grava `Pessoas` com `indicador` e `indicador_financiador` nulos. Como as FKs são `SET_NULL`, resultados órfãos de indicadores apagados ficam indistinguíveis dos virtuais. | `views/ajax.py`, `views/atividade_indicadores_parse.py` | Total de pessoas por atividade não entra em nenhuma meta nem relatório. **Contraria a decisão [D4](../conhecimento/decisoes/D4-pessoas-virtual.md).** |
| F4 | Dashboard Danida conta rascunhos nos totais e gráficos de registros e lista rascunhos de qualquer equipe em "últimos registros". Projetos Danida identificados por `icontains('danida')` em nome e financiador. | `views/dashboard_danida.py` | Números de execução inflados; vazamento de rascunhos entre equipes. |
| F5 | `Meta` sem unicidade por `(atividade, indicador, período)`. Sem `data_inicio`, não há recorte temporal. | `models_indicadores.py` | Metas sobrepostas contam o mesmo realizado mais de uma vez nos totais por tipo. |
| F6 | Área e áreas protegidas somam a área inteira de cada território em cada registro; sobreposição TI/UC conta em dobro. | `signals.py` (`recalcular_area`), `views/atividade_indicadores_utils.py` | **Contraria a decisão [D1b](../conhecimento/decisoes/D1b-hectares.md)** (territórios distintos, sem repetição). Resolver exige agregação por território distinto no período e, para sobreposição, geometria. |

### 3.2. Estruturais

| # | Problema | Onde |
|---|---|---|
| F7 | A TI do registro vira texto em `local` ("Nome — TI (região)"); não há FK. | `forms.py` (`clean`) |
| F8 | `projeto`, `componente` e `atividade` redundantes no registro, sem constraint de coerência. Metas filtram por atividade; dashboards por projeto. | `models_registros.py` |
| F9 | Exclusão em cascata (`CASCADE`) de `Projeto`, `Componente`, `Atividade`, `Equipe`, `EquipeProjeto` destrói fisicamente registros e resultados, contornando o soft-delete. | `models_projetos.py`, `models_registros.py` |
| F10 | Sem `criado_em`/`atualizado_em` em `AtividadeRegistro`; sem histórico de reaberturas. | `models_registros.py` |
| F11 | Duplicação de esquema: `Indicador`/`IndicadorFinanciador`, `Meta`/`MetaFinanciador`, 28 mapas paralelos na gravação. Um novo tipo de indicador toca cerca de seis pontos. | `models_indicadores.py`, `views/atividade_indicadores_*.py` |
| F12 | Cinco tabelas de organização sem ligação; `Organizacoes` guarda só contagens. | `models_projetos.py`, `models_movimento.py`, `models_produtos.py` |
| F13 | Territórios sem código oficial. `TIs` única por nome com etnia/município/UF em texto. `UC`/`PA`/`TUC` sem unicidade. `TIs.regiao` texto sem relação com `OIsRegional`. | `models_movimento.py`, `models_areas.py` |
| F14 | `Projeto` sem vigência, valor, status, responsável. Metas só por atividade; sem indicador de resultado ou de projeto. | `models_projetos.py` |

### 3.3. Pontos de atenção
- `Equipe.cpf` e `Indigena.cpf/rg` em texto claro.
- Campos narrativos de 255 caracteres (`desafios`, `propostas`, `sucesso`, `melhores_praticas`).
- `Pessoas`: no banco só `homens ≤ total` e `mulheres ≤ total`; o restante é validação de aplicação, ignorada no rascunho.

---

## 4. Conciliação com o documento de referência

| Afirmação na referência | Verificação no código |
|---|---|
| Miniaturas geradas de forma assíncrona | Síncronas, dentro de `save()`. Celery sem tasks. |
| "CheckConstraints estritas" em `Pessoas` | Apenas duas no banco; demais são `clean()`. |
| Planos medidos por score ponderado | Só em `MetaFinanciador`, caminho inoperante (F2). |
| "Regra de ouro" finalizado + não deletado em todas as métricas | Vale em `Meta.realizado`; não é aplicada aos registros no dashboard Danida (F4). |
| `dashboard_danida.py` como base para o consultor | Protótipo com N+1 e F4/F5; serve de referência de intenção, não de regra. |
| PR #56 "auditoria de ações" | Correções operacionais (TLS, deploy, CSS) decorrentes de auditoria do site; não é trilha de auditoria de dados. |
| UC/PA/TUC "prontos para receber geometria" | Sem código oficial nem unicidade; carga exigirá deduplicação prévia (F13). |
| Lacuna financeira e dados sensíveis | Confirmadas. |

---

## 5. Decisões validadas (12/11/2026)

> **Registro de decisões:** as decisões desta seção vivem em `docs/conhecimento/decisoes/` (fonte única; transistir/terralab-ieb#62). O texto original está no commit `9db66d6`. Índice: [INDEX](../conhecimento/INDEX.md).

- [D1a](../conhecimento/decisoes/D1a-pessoas.md) — Pessoas — aprovada
- [D1b](../conhecimento/decisoes/D1b-hectares.md) — Hectares — aprovada
- [D2](../conhecimento/decisoes/D2-planos.md) — Planos — aprovada
- [D3](../conhecimento/decisoes/D3-planos-e-rascunho.md) — Planos e rascunho — aprovada
- [D4](../conhecimento/decisoes/D4-pessoas-virtual.md) — Pessoas virtual — aprovada
- [D5](../conhecimento/decisoes/D5-metas.md) — Metas — aprovada
- [D6](../conhecimento/decisoes/D6-financiadores.md) — Financiadores — aprovada
- [D7](../conhecimento/decisoes/D7-dominio-indigena-saude-educacao.md) — Domínio indígena / saúde / educação — aprovada
- [D8](../conhecimento/decisoes/D8-banco.md) — Banco — aprovada
- [D9](../conhecimento/decisoes/D9-territorio-do-registro.md) — Território do registro — substituída
- [D10](../conhecimento/decisoes/D10-fonte-territorial.md) — Fonte territorial — aprovada
- [D11](../conhecimento/decisoes/D11-organizacoes.md) — Organizações — adiada
- [D12](../conhecimento/decisoes/D12-exclusao-fisica.md) — Exclusão física — aprovada
- [D13](../conhecimento/decisoes/D13-sequencia.md) — Sequência — aprovada
- [D14](../conhecimento/decisoes/D14-formulario-v1.md) — Formulário v1 — aprovada
- [D15](../conhecimento/decisoes/D15-consultor-de-dashboards.md) — Consultor de dashboards — aprovada
- [D16](../conhecimento/decisoes/D16-financeiro.md) — Financeiro — aprovada

---

## 6. Pendências abertas

1. **Organizações:** desenhar a convergência das cinco tabelas ([D11](../conhecimento/decisoes/D11-organizacoes.md)) antes de qualquer cadastro de parceiros.
2. **LGPD como requisito de desenho:** [D7](../conhecimento/decisoes/D7-dominio-indigena-saude-educacao.md) mantém `Indigena` com CPF, RG, etnia e nascimento. Isso torna perfis de acesso, mascaramento e segregação de dados sensíveis um requisito da Fase 4, não uma observação.
3. **Cópia de produção:** planejar extração anonimizada, somente leitura, para medir volumes e inconsistências reais ([D8](../conhecimento/decisoes/D8-banco.md)).
4. **Branch `feature/ieb-51`:** decidir se o commit pendente entra ou é descartado.
5. **`STATUS.md`:** atualizar ou remover.

---

## 7. Insumos para o plano da Fase 2

Sem antecipar o plano, o diagnóstico implica que ele deve cobrir, nesta ordem de dependência:

1. **Correção dos números (F1–F6)** em conformidade com [D1a](../conhecimento/decisoes/D1a-pessoas.md), [D1b](../conhecimento/decisoes/D1b-hectares.md), [D3](../conhecimento/decisoes/D3-planos-e-rascunho.md), [D4](../conhecimento/decisoes/D4-pessoas-virtual.md) e [D5](../conhecimento/decisoes/D5-metas.md), antes de qualquer dashboard entregue ao consultor. Dashboards sobre números errados consolidam o erro.
2. **Vínculo registro ↔ TI (F7, [D9](../conhecimento/decisoes/D9-territorio-do-registro.md))**, pré-requisito da visão territorial da Fase 3 e da agregação de hectares distintos ([D1b](../conhecimento/decisoes/D1b-hectares.md)).
3. **Proteção do histórico (F9, F10, [D12](../conhecimento/decisoes/D12-exclusao-fisica.md)):** `PROTECT` nas cadeias que atingem registros finalizados e carimbos de tempo.
4. **Metas agregáveis ([D5](../conhecimento/decisoes/D5-metas.md), F5, F8):** unicidade de meta por período e coerência projeto/componente/atividade no registro.
5. **Aposentadoria do v1 ([D14](../conhecimento/decisoes/D14-formulario-v1.md))** e limpeza de rotas de teste.
6. **Camada de leitura estável para o consultor ([D15](../conhecimento/decisoes/D15-consultor-de-dashboards.md)):** views SQL ou API com a regra única "finalizado e não deletado", a definir no plano.
7. **Territórios FUNAI ([D10](../conhecimento/decisoes/D10-fonte-territorial.md), F13):** códigos oficiais em `TIs`, e desenho de `UC`/`PA`/`TUC` para receber geometria.

Fora do escopo imediato: financeiro ([D16](../conhecimento/decisoes/D16-financeiro.md)), cadastro único de organizações ([D11](../conhecimento/decisoes/D11-organizacoes.md), aguarda desenho), domínio indígena ([D7](../conhecimento/decisoes/D7-dominio-indigena-saude-educacao.md), aguarda Fase 4).
