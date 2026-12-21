# Ficha-piloto — Pessoas (participações)

Ficha no formato do [modelo](ficha-modelo.md). Entrega inicial da C2. Código verificado em 2026-11-16; evidência P1 de 2026-11-13 (`docs/rev_nov26/p1-estado-dados.md`, cópia anonimizada).

## 1. Identificação

- **Indicador(es):** indicadores IEB e de financiador do tipo `pessoas`; IEB-PART (G-IEB-PART), planejado.
- **Arquétipo:** aditivo (fluxo de participações).
- **Nível na cadeia de resultados:** sem decisão por indicador (rodada de indicadores).
- **Resultado do quadro lógico:** sem decisão.

## 2. Contrato da métrica

| Campo | Decisão | Código | Teste existente | Evidência P1 | Em aberto |
|---|---|---|---|---|---|
| Definição | Participações em atividades, não pessoas únicas ([D1a](../decisoes/D1a-pessoas.md)) | `models_resultados.py::Pessoas` | `test_indicadores_pessoas_organizacoes.py` | — | Pessoas únicas pela lista de presença (futuro) |
| Unidade | Uma participação por pessoa presente na atividade | `Pessoas.total_pessoas` | idem | — | — |
| Fonte | A contagem feita na atividade, em geral pela lista de presença ([D1a](../decisoes/D1a-pessoas.md)) | `views/atividade_indicadores_pessoas.py::_criar_pessoas` | `test_criar_pessoas_*` | — | Lista digital ou extração (depende da #63) |
| Operação | Soma | `models_indicadores.py::Meta.realizado` (`SUM_MAP['pessoas']`) | — | — | — |
| Base e meta | Meta por atividade; projeto = soma (aditivo; [D5](../decisoes/D5-metas.md)) | `Meta.base`, `Meta.meta` | — | 23 metas IEB | Regra da base na ficha (DEC-36) |
| Percentual | Avanço entre base e meta; provisória: `realizado ÷ (meta − base)`; agregado dos aditivos `Σ realizado ÷ (Σ meta − Σ base)` (DEC-18) | `Meta.percentual` = realizado ÷ meta | — | — | Fórmula definitiva (rodada de indicadores) |
| Período | Data do fato = início da atividade; apuração desde o início da vigência do Projeto (ou da `data_inicio`); prazo = referência; posteriores ao prazo, na vigência, entram com aviso (DEC-19) | `Meta.realizado` filtra por `data_inicio` só se a Meta tem início | — | — | Vigência ainda não existe no `Projeto` |
| Data do registro | Guardada à parte (DEC-19) | só `finalizado_em` | — | — | `criado_em` (B4) |
| Escopo | Hierarquia lida da atividade (DEC-22) | filtro por `atividade` da Meta | — | 0 registros incoerentes | — |
| Duplicidade | Sem decisão | Um satélite por indicador por registro (`models_utils.py::_satellite_constraints`) | — | — | Participantes de eventos × Pessoas (DEC-25) |
| Estado | Finalizado (olhar vivo) e validado (relatório) (DEC-39) | só `STATUS_FINALIZADO`; soft-delete excluído pelo manager | `test_form_v2_a1_transicoes.py` | 21 finalizados ativos | Validação (planejada) |
| Equivalência | Visão IEB soma equivalentes; visão do financiador separada (DEC-21) | loop `equivalente_ieb` em `Meta.realizado` | — | 0 indicadores de financiador | Versionamento |
| Verificação | Lista de presença (meio de verificação) | `AtividadeRegistroListaPresenca` | `test_upload_anexos.py` | — | Critério de validação do coordenador |

## 3. Caminho no código

1. Formulário: `static/ieb/js/v2/indicadores.js`; indicadores disponíveis via `views/ajax.py::load_indicadores` (injeta "Pessoas" virtual com id `-999`).
2. Parse: `views/atividade_indicadores_parse.py::_parse_post_indicadores` (ramos `-999`).
3. Satélite: `views/atividade_indicadores_create.py::_criar_objetos_indicadores` → `views/atividade_indicadores_pessoas.py::_criar_pessoas`.
4. Apuração: `models_indicadores.py::Meta.realizado`, `MetaFinanciador.realizado`.
5. Consumidores: `views/dashboard_danida.py::dash_danida_view`, `views/dashboard_monitoramento.py::monitoramento_metas_view`.

## 4. Divergências (comportamento observado, não é regra)

- O percentual ignora a linha de base (DEC-18).
- Hoje, sem início na Meta, não há limite de período; com início, os registros posteriores ao prazo ficam de fora e não há aviso. A DEC-19 manda incluí-los, com aviso de entrada depois da meta.
- O id `-999` gera Pessoas sem indicador, fora de toda apuração ([D4](../decisoes/D4-pessoas-virtual.md)). P1: 13 linhas em finalizados ativos, com 308 participações, e 1 em rascunho excluído.
- `load_indicadores` ignora o período da Meta.
- `Evento.participantes` é outra fonte de participantes no mesmo registro (DEC-25).

## 5. Texto de orientação

Sem decisão. A rodada de indicadores define o texto (DEC-36).

## 6. Testes e perguntas atendidas

- Testes: `test_indicadores_pessoas_organizacoes.py`, `test_form_v2_a1_transicoes.py`.
- Perguntas: PC-01 (quanto da meta foi realizado), PC-04 (participações por território), PC-06 (atividades do período com participantes).
