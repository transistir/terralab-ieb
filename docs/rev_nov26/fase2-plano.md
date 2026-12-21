# Fase 2 — Plano de implementação (v2, pós-revisão)

> **Data:** 12 de novembro de 2026 · **Atualização de decisões:** 13 de novembro de 2026
> **Entrada:** issue [#60](https://github.com/transistir/terralab-ieb/issues/60) e `docs/rev_nov26/fase1-diagnostico-consolidado.md`
> **Autor:** Claude (sessão principal). **Revisão cega:** agente separado, sem contexto da sessão. Resultado na seção 10; ajustes incorporados nesta versão.
> **Status:** DEC-1 a DEC-8 decididas em 12/11/2026 e decisões complementares em 13/11/2026. P0/P1 executados e revisados em cópia anonimizada; resultados registrados em `p1-estado-dados.md`. O dump bruto foi removido do servidor e da máquina local. O gestor confirmou que o registro real ID `34` (cópia anonimizada) deveria ter dados de participantes; o preenchimento verificável fica pendente até localizar a informação. Não inventar valores. O PR #61 foi fechado sem merge; a continuidade é no fork `epassarojr/terralab-ieb`, em incrementos pequenos.
> **Regras herdadas do `AGENTS.md`:** arquivos < 400 linhas; TDD; branches `feature/` a partir de `develop`; PRs contra `develop`.

---

## 0. Princípios

1. **Uma regra de apuração, um lugar.** `Meta.realizado`, `MetaFinanciador.realizado`, dashboards, portal e camada de leitura saem do mesmo módulo `ieb/apuracao/`.
2. **Medir antes de migrar.** Toda migration que toca dado existente (órfãos, duplicatas, casamento de texto) só é escrita depois de contagem na cópia anonimizada de produção (passo 0).
3. **Comportamento antes de estrutura.** Correções de número (bloco A) antes de mudanças de esquema maiores (bloco B).
4. **PRs pequenos**, sem misturar refatoração com mudança de regra. Migrations serializadas (uma branch de migration por vez).
5. **Gates por aceite e evidência.** Uma etapa só é concluída quando seus critérios de aceite e evidências estão registrados. A3, A5, B1 e B2 não começam sem P1 executado e revisado; dependências independentes podem avançar.

---

## 1. Decisões do gestor (12/11/2026 e 13/11/2026)

> **Registro de decisões:** as decisões desta seção vivem em `docs/conhecimento/decisoes/` (fonte única; transistir/terralab-ieb#62). O texto original está no commit `c73754b`. Índice: [INDEX](../conhecimento/INDEX.md).

- [DEC-1](../conhecimento/decisoes/DEC-1-apuracao-de-planos.md) — Apuração de planos ([D2](../conhecimento/decisoes/D2-planos.md)) — aprovada
- [DEC-2](../conhecimento/decisoes/DEC-2-meta-data-inicio.md) — Meta.data_inicio — substituída
- [DEC-3](../conhecimento/decisoes/DEC-3-camada-de-leitura.md) — Camada de leitura — aprovada
- [DEC-4](../conhecimento/decisoes/DEC-4-apresentacao-moore-teste-parcerias-script.md) — apresentacao_moore, teste_parcerias, script.js — aprovada
- [DEC-5](../conhecimento/decisoes/DEC-5-sobreposicao-ti-uc.md) — Sobreposição TI/UC — aprovada
- [DEC-6](../conhecimento/decisoes/DEC-6-participantes.md) — Participantes — aprovada
- [DEC-7](../conhecimento/decisoes/DEC-7-reabrir-registro-que-alterou-plano.md) — Reabrir registro que alterou plano — aprovada
- [DEC-8](../conhecimento/decisoes/DEC-8-rota-do-formulario.md) — Rota do formulário — aprovada
- [DEC-9](../conhecimento/decisoes/DEC-9-falha-ao-finalizar.md) — Falha ao finalizar — aprovada
- [DEC-10](../conhecimento/decisoes/DEC-10-exclusao-de-registro.md) — Exclusão de registro — aprovada
- [DEC-11](../conhecimento/decisoes/DEC-11-exclusao-de-catalogo.md) — Exclusão de catálogo — aprovada
- [DEC-12](../conhecimento/decisoes/DEC-12-consistencia-da-camada-de-leitura.md) — Consistência da camada de leitura — aprovada
- [DEC-13](../conhecimento/decisoes/DEC-13-validacao-e-avanco.md) — Validação e avanço — aprovada
- [DEC-14](../conhecimento/decisoes/DEC-14-continuidade-do-trabalho.md) — Continuidade do trabalho — aprovada

---

## 2. Passo 0 — medição (sem código de aplicação)

**P0. Cópia anonimizada de produção ([D8](../conhecimento/decisoes/D8-banco.md)).** Os scripts de exportação/restauração (`docker/scripts/dump_producao.sh` e `docker/scripts/restaurar_anonimizado.sh`) e o SQL de anonimização (`Equipe.cpf/nome`, `email_organizacao`, `auth_user.{email,first_name,last_name}`, `Indigena.*`) operam sobre uma cópia controlada. Execução pelo gestor; o agente nunca acessa produção. O dump bruto deve ter permissões restritas antes de qualquer escrita, inclusive em caso de falha.

**P1. Relatório de estado dos dados**, consulta somente leitura na cópia, gravado em `docs/rev_nov26/p1-estado-dados.md`:
- órfãos (ambos FKs nulos) por satélite, 15 tabelas, separando os que têm indicador `pessoas` IEB na atividade (ambíguos) dos que não têm (virtuais);
- `Indicador.codigo` duplicados;
- metas com período sobreposto por atividade+indicador, em `Meta` e `MetaFinanciador`;
- registros cujo `local` casa com `^(.+) — TI( \(.+\))?$` e cujo nome existe em `TIs`;
- registros com projeto/componente/atividade incoerentes;
- registros finalizados sem satélite `Pessoas`.

**Gate P0/P1 — executado e revisado em 13/11/2026:** os três achados P1 da revisão (proteção do dump, verificação de anonimização com `UNION ALL` e execução de consultas SQL multilinha) foram corrigidos; os testes foram aprovados; o fluxo foi executado ponta a ponta numa cópia controlada, restaurando em banco separado, verificando anonimização e rodando as nove consultas. O gestor confirmou a origem da cópia e a remoção do dump bruto do servidor e da máquina local. O único registro finalizado sem `Pessoas` é real (ID `34` na cópia anonimizada) e deveria ter dados de participantes; seu preenchimento verificável fica pendente até localizar a informação. Resultados e encaminhamento estão em `docs/rev_nov26/p1-estado-dados.md`. O pacote de medição está concluído; o tratamento do registro entra como pendência de A1/A3, sem inserir participações presumidas. Itens dependentes podem avançar no planejamento, cobrindo o caso nos critérios e testes correspondentes.

---

## 3. Bloco A — correção dos números

### A0. Módulo único de apuração (fundação, zero mudança de comportamento)
- **Revisão (transistir/terralab-ieb#62):** ver DEC-18, DEC-19 e [impacto-fase2](../conhecimento/impacto-fase2.md). O redesenho de models e migrations fica para a issue do item.
- **Criar** `src/ieb/apuracao/`: `__init__.py`, `regras.py` (tipo → satélite/campo), `escopo.py` (`registros_apuraveis(...)`, sempre `finalizado` e `deleted_at IS NULL`), `realizado.py`.
- **Alterar** `models_indicadores.py`: as duas propriedades `realizado` delegam; remover `SUM_MAP` duplicados. `dashboard_danida.py`, `dashboard_monitoramento.py`, `dashboard_apresentacao.py` usam o módulo.
- **Testes:** caracterização escrita **antes** da extração, dividida em `test_apuracao_contagem.py` (pessoas, organizações, eventos, redes, pequenos projetos, fundos, leis) e `test_apuracao_valores.py` (área, áreas protegidas, parcerias, mobilizados, produtos, contratos, planos), ambos < 400 linhas.

### A1. Planos só mudam o catálogo na finalização (F1 → [D3](../conhecimento/decisoes/D3-planos-e-rascunho.md), DEC-7)
- **Revisão (transistir/terralab-ieb#62):** ver [D3](../conhecimento/decisoes/D3-planos-e-rascunho.md), DEC-7, DEC-39 e [impacto-fase2](../conhecimento/impacto-fase2.md). O redesenho de models e migrations fica para a issue do item.
- **Alterar** `models_produtos.py`: `Planos.save()` só persiste.
- **Criar** `src/ieb/servicos/finalizacao.py`: `finalizar_registro(registro, usuario)`, em `transaction.atomic()`: (1) `registro.full_clean()`; (2) **bloqueia se o registro tem indicador `pessoas` esperado e nenhum satélite `Pessoas` válido** (hoje a edição finaliza ignorando `erros_pessoas`); (3) para cada `Planos` com `situacao_nova`, `select_for_update` no `Plano`, atualiza catálogo, cria `PlanoHistorico` com FK `atividade_registro`; (4) `registro.finalizar(usuario)`. Contrato: levanta `FinalizacaoInvalida(erros)`; as views traduzem em mensagens.
- **Alterar** `atividade_form.py`: **reordenar** — indicadores são gravados antes de tentar finalizar. Se a validação impedir a finalização, preservar as alterações como rascunho; não atualizar status finalizado, catálogo ou histórico. A tentativa bem-sucedida executa atomicamente a transição do registro e os efeitos no catálogo/histórico. `atividade_edicao.py` e `atividade_status.py` chamam o serviço.
- **Reabrir / soft-delete de finalizado (DEC-7, DEC-10):** `servicos/finalizacao.py::reabrir_registro(registro, usuario)`: para cada histórico gerado pelo registro, se for o mais recente do plano, reverte `Plano.situacao` para `situacao_anterior` e marca `revertida_em`; senão, não toca e registra aviso (exibido no detalhe). Soft-delete mantém o registro e seus dados submetidos para auditoria, exclui-os da apuração e dispara recálculo dos valores afetados; não apaga Projeto, Componente, Atividade ou outros objetos de catálogo relacionados. Apuração (DEC-1) ignora históricos com `revertida_em`.
- **Migration:** `PlanoHistorico.atividade_registro` (nullable, `SET_NULL`); `PlanoHistorico.revertida_em` (nullable); `PlanoHistorico.plano` de `CASCADE` para `PROTECT`.
- **Testes:** reescrever `test_planos.py` (manter o teste de concorrência em `TransactionTestCase`, agora contra o serviço) e `test_indicadores_planos_integration.py`; casos: rascunho não altera; finalizar altera e historia; três edições de rascunho → `situacao_anterior` correta; falha ao finalizar preserva campos/satélites como rascunho sem alterar catálogo/status/histórico; descartar nada; reabrir com transição mais recente → reverte e marca; reabrir com transição posterior de outro registro → não reverte, aviso; refinalizar sem mudança → sem histórico novo; finalizar com Pessoas inválida → bloqueado; soft-delete remove da apuração e recalcula sem apagar catálogo.

### A2. Planos: financiador, tipo de relação e duas medidas (F2 → [D2](../conhecimento/decisoes/D2-planos.md), DEC-1)
- **Migration:** `Planos.tipo_relacao` (choices: `elaboracao`, `revisao`, `implementacao`, `outro`; backfill dos existentes = `outro`); `Planos.situacao_nova` passa a opcional de fato (já é `blank=True`).
- **Alterar** `atividade_indicadores_parse.py` (remover `and not is_fin`; ler `tipo_relacao`), `atividade_indicadores_utils.py` (`fin_planos_map`), `atividade_indicadores_create.py` (ramo fin; grava `Planos` quando há plano + tipo de relação, com ou sem nova situação).
- **Alterar** `static/ieb/js/v2/indicadores.js`: select "tipo de relação" obrigatório; "nova situação" com opção "manter"; incluir `em implementacao` (hoje omitida). `atividade_config.py` se necessário para as opções.
- **Alterar** `apuracao/regras.py`: `planos` (medida 1) lê `PlanoHistorico` não revertido; remove o caminho "score do último". Nova função `atividades_por_plano(escopo)` → registros finalizados × plano × tipo de relação × projeto (medida 2), exposta em `monitoramento_metas_view`/dashboard e em `leitura.plano_atividades` (C1).
- **Testes:** gravação via fin; gravação sem nova situação (só relação); `realizado` idêntico IEB/fin para o mesmo histórico; período; `atividades_por_plano` por projeto e tipo.

### A3. Indicador real de participantes (F3 → [D4](../conhecimento/decisoes/D4-pessoas-virtual.md), DEC-6; absorve #51)
- **Revisão (transistir/terralab-ieb#62):** ver DEC-6, DEC-25 e [impacto-fase2](../conhecimento/impacto-fase2.md). O redesenho de models e migrations fica para a issue do item.
- **Pré-requisito:** P1 (órfãos por satélite).
- **Migration 1 (dados):** `UniqueConstraint(Indicador.codigo)` após dedup; cria `IEB-PART`. Backfill de órfãos **por satélite e por caso**, conforme P1: `Pessoas` sem indicador `pessoas` IEB na atividade → `IEB-PART`; órfãos ambíguos (atividade com indicador do tipo) → inferir pela `Meta` da atividade quando única, senão listar para decisão manual; órfãos de outros 14 satélites → mesma regra; `AtividadeRegistroModelo` incluído.
- **Migration 2 (esquema):** só após a 1 zerar órfãos: `indicador`/`indicador_financiador` de `SET_NULL` para `PROTECT` nos 15 satélites; `CheckConstraint` "pelo menos um" em `_satellite_constraints` (com o NAND existente, resulta "exatamente um").
- **Alterar** `ajax.py::load_indicadores`: injeta `IEB-PART` real no lugar do dict `-999`; `atividade_indicadores_parse.py`: remove os ramos `-999`. `helpers_bound_state.py` já reidrata por `item.id`; **o código do commit `f113450` fica obsoleto**; aproveita-se só o teste, adaptado.
- **Alterar** `admin.py` (já dividido, ver PR-S): `has_delete_permission` falso para `IEB-PART`.
- **Apuração:** `apuracao.participacoes(nivel, filtros)` = `IEB-PART` + indicadores `pessoas` IEB + fin equivalentes.
- **Testes:** ajustar `test_form_v2_a1_transicoes.py` e `test_indicadores_pessoas_organizacoes.py` (criam `Pessoas` sem indicador); novos: constraint, `load_indicadores` sem id negativo, backfill por caso, `participacoes` por nível.
- Fecha #51; branch `feature/ieb-51-*` é encerrada.

### A4. Dashboards e portal com regra única; financiador por FK (F4)
- **Revisão (transistir/terralab-ieb#62):** ver DEC-22, DEC-40 e [impacto-fase2](../conhecimento/impacto-fase2.md). O redesenho de models e migrations fica para a issue do item.
- **Alterar** `dashboard_danida.py`: `registros_qs` via `escopo.registros_apuraveis`; "últimos registros" só finalizados; projetos por `Q(financiadores__sigla__iexact=s) | Q(projeto_pai__financiadores__sigla__iexact=s)` (subprojetos herdam); parâmetro `?financiador=`, default `DANIDA`; rota antiga mantida como alias.
- **Alterar** `dashboard_apresentacao.py::ieb_index_view`: `total_registros` só finalizados (hoje conta rascunhos).
- **Alterar** `monitoramento_metas_view`: apuração em lote, sem N+1.
- **Testes:** rascunho fora dos totais e dos "últimos"; projeto com "danida" no nome e sem financiador fora; subprojeto dentro; `assertNumQueries`.

### A5. Metas sem sobreposição e agregação por nível (F5 → [D5](../conhecimento/decisoes/D5-metas.md), DEC-2)
- **Revisão (transistir/terralab-ieb#62):** ver DEC-19, DEC-29 e [impacto-fase2](../conhecimento/impacto-fase2.md). O redesenho de models e migrations fica para a issue do item.
- **Pré-requisito:** P1 (sobreposições atuais) e dedup manual pelo gestor.
- **Migration:** extensão `btree_gist`; `ExclusionConstraint` em `Meta` **e** `MetaFinanciador` sobre `(atividade, indicador, daterange)`. `data_inicio` permanece opcional (DEC-2).
- **Alterar** `importar_metas.py`: lookup inclui período; `full_clean()` antes de criar.
- **Criar** `apuracao/agregacao.py`: `metas_por_nivel(nivel, filtros)`, **sensível ao tipo**: para `area`/`areas_protegidas` chama `territorios_tocados(escopo=nível)` em vez de somar atividades (senão viola [D1b](../conhecimento/decisoes/D1b-hectares.md)); demais tipos somam.
- **Alterar** `monitoramento_metas_view`: seletor de nível.
- **Testes:** sobreposição rejeitada no banco (não só em `clean`); componente = soma das atividades para pessoas; componente ≠ soma para hectares com TI repetida.

### A6. Hectares por território distinto (F6 → [D1b](../conhecimento/decisoes/D1b-hectares.md), DEC-5)
- **Revisão (transistir/terralab-ieb#62):** ver DEC-16, [D1b](../conhecimento/decisoes/D1b-hectares.md) e [impacto-fase2](../conhecimento/impacto-fase2.md). O redesenho de models e migrations fica para a issue do item.
- **Alterar** `apuracao/regras.py`: `territorios_tocados(escopo)` → conjunto distinto de TIs/UC/PA/TUC via `Area` e `AreasProtegidas`; `realizado` = soma de `area` dos distintos + soma de `ha_restrito` (não deduplicável, documentado). `Area.total_ha` continua como valor do registro, não entra em soma.
- **Testes:** mesma TI em 3 registros conta 1×; TI + UC somam; `ha_restrito` soma sempre; período.

---

## 4. Bloco B — estrutura

### B1. FK registro → TI (F7 → [D9](../conhecimento/decisoes/D9-territorio-do-registro.md))
- **Revisão (transistir/terralab-ieb#62):** ver DEC-15 e [impacto-fase2](../conhecimento/impacto-fase2.md). O redesenho de models e migrations fica para a issue do item.
- **Pré-requisito:** P1 (taxa de casamento; registros anteriores aos rótulos `D12+D13` do código do seletor de TI, de transistir/terralab-ieb#39, que não são as decisões de mesmo número têm `local` livre).
- **Migration:** `AtividadeRegistro.ti = FK(TIs, null, PROTECT, related_name='registros')`. Backfill por regex `^(.+) — TI( \(.+\))?$` com nome em `TIs`; não casados listados em log. `TIs` passa a exigir reatribuição antes de dedup futura (documentar em `import_tis_geojson`).
- **Alterar** `forms.py::clean` (grava `ti`, mantém `local` para exibição), `helpers_bound_state.py` (reidrata a partir de `ti`), detalhe com link.
- **Testes:** gravação, ausência, backfill casa/não casa, reidratação.

### B2. Coerência projeto/componente/atividade (F8)
- **Revisão (transistir/terralab-ieb#62):** ver DEC-22 e [impacto-fase2](../conhecimento/impacto-fase2.md). O redesenho de models e migrations fica para a issue do item.
- **Pré-requisito:** P1.
- **Alterar** `models_registros.py::clean()`; `finalizar_registro` já chama `full_clean()` (A1).
- **Migration (dados):** só relatório; incoerentes não são corrigidos automaticamente.
- **Testes:** finalizar incoerente falha; rascunho aceito com aviso no detalhe.

### B3. Proteção contra exclusão em cascata (F9 → [D12](../conhecimento/decisoes/D12-exclusao-fisica.md))
- **Migration:** `PROTECT` em `AtividadeRegistro.{projeto, componente, atividade, equipe_projeto}`, `EquipeProjeto.equipe`, `Componente.projeto`, `Atividade.componente`. Bloqueia exclusão de catálogo se houver qualquer registro relacionado, inclusive rascunho e soft-deleted (`all_objects`). Uma exclusão de registro nunca apaga os objetos de catálogo relacionados. Esta regra amplia o critério 8 da issue #60; alinhar o critério antes da implementação.
- **Alterar** `admin/`: mensagem clara em `ProtectedError`; campo `Projeto.ativo` + ação "desativar/arquivar". Verificar `setup_dados_dev_danida` (se apaga/recria projetos, adaptar).
- **Testes:** `ProtectedError` para registro ativo e soft-deleted; desativar/arquivar; apagar projeto sem registros ainda funciona; comando de seed continua verde.

### B4. Carimbos e trilha de status (F10)
- **Revisão (transistir/terralab-ieb#62):** ver DEC-39 e [impacto-fase2](../conhecimento/impacto-fase2.md). O redesenho de models e migrations fica para a issue do item.
- **Migration:** `criado_em` (default one-off + `RunPython` de backfill = `finalizado_em` ou `data_inicio` ou agora), `atualizado_em`; tabela `AtividadeRegistroEvento(registro, tipo, usuario, em)`.
- **Alterar** `models_registros.py`: transições recebem `usuario` e gravam evento; detalhe mostra linha do tempo.
- **Testes:** evento por transição; backfill.

### B5. Aposentar v1 e rotas de teste ([D14](../conhecimento/decisoes/D14-formulario-v1.md), DEC-4, DEC-8)
- **Remover:** `atividade_registro_view`, `atividade_registro_form.html`, `_build_indicadores_config_legado`, ramo `if 'v2' in template`, `teste_parcerias`, `apresentacao_moore` (view, template, rota), `script.js` se exclusivo, reexports em `views/__init__.py` e `views/atividade.py`.
- **URLs:** `atividade_registro/` passa a servir o v2 com o nome `atividade_registro_v2` mantido; `/v2/` redireciona 301.
- **Testes:** ajustar `test_portal.py:50`, `test_seguranca.py:111-112`; remover testes exclusivos do v1; `grep` por cada símbolo removido.

### PR-S. Split de `admin.py` (pré-requisito de A3, A5, B3)
- `admin/__init__.py` (fachada) + `admin/projetos.py`, `admin/indicadores.py`, `admin/registros.py`, `admin/catalogos.py`. Sem mudança de comportamento; teste de que todos os modelos continuam registrados.

---

## 5. Bloco C — leitura e metodologia

### C2. Metodologia de M&A (antes de C1)
- **Revisão (transistir/terralab-ieb#62):** a C2 passa a ser o conjunto de fichas em [mapa/](../conhecimento/mapa/ficha-modelo.md). Entrega inicial: modelo + 3 fichas-piloto; C2 aberta; gate C1 e validação do consultor mantidos (bloco F, F-G4; DEC-36). O texto abaixo é o plano original.
- `docs/rev_nov26/metodologia-ma.md`: por tipo, o que mede, unidade, regra, agregação por nível e período, soma fin → IEB, limitações (DEC-5, `ha_restrito`, participações ≠ pessoas). **Validada pelo consultor antes de C1.**

### C1. Camada de leitura (DEC-3)
- **Revisão (transistir/terralab-ieb#62):** ver DEC-18, DEC-3 e [impacto-fase2](../conhecimento/impacto-fase2.md). O redesenho de models e migrations fica para a issue do item.
- **Criar** tabela `leitura_realizado(meta_id|meta_fin_id, nivel, periodo, realizado, percentual, calculado_em)` mantida por `apuracao` nos serviços de domínio de finalização, reabertura e soft-delete. Toda escrita que afeta a apuração passa por esses serviços; alterações operacionais fora do fluxo são cobertas por `recalcular_apuracao` idempotente e por reconciliação periódica, com divergências registradas e corrigidas.
- **Migration `RunSQL`** idempotente ("drop & create") a partir de um módulo único `apuracao/sql_views.py`: schema `leitura` com `registro`, `resultado_<tipo>` (15), `meta_realizado` (projeção da tabela acima), `territorio_tocado`, `participacoes`, `plano_atividades` (DEC-1, medida 2). **Padrão declarado:** toda migration futura que altere coluna exposta por view roda a migration de views depois; `migrate` no CI valida.
- **Ops:** papel `leitura_ro` (`USAGE` no schema, `SELECT` nas views, nada em `public`); validar `CREATE SCHEMA` com o usuário da app no Docker e no test runner.
- **Testes:** views existem; `meta_realizado` = `apuracao.realizado`; rascunho ausente; `recalcular_apuracao` idempotente.

---

## 6. Bloco D — operacional

- **OP-2** (antes D2). Fechar `feature/ieb-51-*` após A3.
- **OP-3** (antes D3). Remover `STATUS.md`.
- **OP-4** (antes D4). Atualizar `AGENTS.md` (papéis do Codex → agente revisor separado): **PR próprio, fora da #60**.

---

## 7. Ordem e PRs

O trabalho permanece no fork `epassarojr/terralab-ieb`. O PR #61 foi fechado sem merge após os apontamentos P1; as correções do pacote P0/P1 foram executadas, testadas e revisadas no PR do fork. Os incrementos seguintes podem ser enviados em PRs menores no fork para teste e revisão. A promoção ao repositório upstream não faz parte deste passo e dependerá de decisão do gestor.

```
P0 ─► P1 ─────────────────────────────────┐
B5 (independente, primeiro)               │
PR-S (split admin)                        │
A0 ─► A4                                  │
   ─► A1 ─► A2                            │
   ─► A6                                  │
   ─► A3 ◄────────────────── P1           │
   ─► B3, B4                              │
A5 ◄── P1 + dedup manual                  │
B1 ◄── P1 ;  B2 ◄── P1 + A1               │
C2 ─► C1 ◄── A5, A6, B1                   │
```

| # | PR | Risco | Migration |
|---|---|---|---|
| 0 | P0 + P1 medição | — | não |
| 1 | B5 remover v1 | baixo | não |
| 2 | PR-S split admin | baixo | não |
| 3 | A0 apuração | baixo | não |
| 4 | A4 dashboards + portal | baixo | não |
| 5 | A1 planos na finalização | médio | sim |
| 6 | A2 planos fin | baixo | não |
| 7 | A6 hectares distintos | baixo | não |
| 8 | B4 carimbos | baixo | sim |
| 9 | B3 PROTECT | médio | sim |
| 10 | A3 participantes | **alto** | sim ×2 |
| 11 | B1 FK TI | médio | sim |
| 12 | A5 metas exclusão | **alto** | sim |
| 13 | B2 coerência | baixo | dados |
| 14 | C2 metodologia | — | — |
| 15 | C1 leitura | médio | RunSQL |
| 16 | OP-3 + OP-4 | — | — |

Migrations (5, 8, 9, 10, 11, 12, 15) são serializadas: nenhuma branch de migration abre antes do merge da anterior.

---

## 8. Limites de 400 linhas
`admin.py` (386) → PR-S. `models_indicadores.py` (339) reduz com A0. `dashboard_danida.py` (304) cresce em A4, cabe. `atividade_indicadores_create.py` (251) cresce em A2, cabe. Testes de apuração divididos em dois arquivos.

---

## 9. Fora do plano
Financeiro ([D16](../conhecimento/decisoes/D16-financeiro.md)), organizações únicas ([D11](../conhecimento/decisoes/D11-organizacoes.md)), geometria UC/PA/TUC e sobreposição (Fase 3), API/parceiros/LGPD indígena (Fase 4), pessoas únicas (roadmap).

---

## 10. Revisão cega — resultado e tratamento

Veredito do revisor: **aprovar com ajustes**. Oito bloqueantes, todos incorporados:

| Apontamento | Tratamento |
|---|---|
| Item 1 da revisão cega, "D1" (cópia de produção), deve ser passo 0; A3/A5/B1/B2 dependem de medir | Seção 2 (P0, P1); dependências explícitas |
| A3: órfãos existem em 13 satélites desde a migration 0024, não só em Pessoas; backfill cego classificaria errado | Backfill por satélite e por caso, após P1; `AtividadeRegistroModelo` incluído; `Indicador.codigo` sem unique → constraint + dedup |
| A5: `UniqueConstraint` não impede sobreposição; `clean()` não roda em `create`; tornar `data_inicio` obrigatório muda os números | `ExclusionConstraint` em `Meta` e `MetaFinanciador`; `data_inicio` continua opcional (DEC-2 revista) |
| A5/A6: somar atividades duplica hectares | `metas_por_nivel` sensível ao tipo |
| A1: criação finaliza antes de gravar indicadores; edição finaliza ignorando erros de Pessoas; "reabrir não reverte" é decisão nova | Reordenação; bloqueio no serviço; DEC-7 |
| A2: template/config já suportam planos fin | Bullet removido; só parser + create + JS (`em implementacao`) |
| DEC-6: nada protege `IEB-PART` | Unique + `has_delete_permission` |
| Ordem: B5 primeiro; C2 antes de C1; split do admin como PR; decidir nome da rota | Tabela da seção 7; DEC-8 |

Apontamentos adicionais aceitos: portal conta rascunhos (A4); `PlanoHistorico.plano` CASCADE destrói histórico (A1); subprojetos sem financiador (A4); JS omite `em implementacao` (A2); DEC-3 trocada para tabela mantida por Python; `AGENTS.md` fora da #60 (OP-4).

Correções factuais aceitas: a constraint existente é NAND, não XOR; são 15 satélites; formato do `local` inclui região; o commit `f113450` fica obsoleto (só o teste aproveita); A4 não reduz `dashboard_danida.py`.
