# Ficha-piloto — Planos

Ficha no formato do [modelo](ficha-modelo.md). Entrega inicial da C2. Código verificado em 2026-11-16; evidência P1 de 2026-11-13 (`docs/rev_nov26/p1-estado-dados.md`). A rodada de planos é **obrigatória antes do código da DEC-1** (plano da #62, issue futura 16): esta ficha registra a divergência e não autoriza mudança.

## 1. Identificação

- **Indicador(es):** indicadores IEB e de financiador do tipo `planos`.
- **Arquétipo:** duas medidas (DEC-1). **Medida 1, transições:** contagem distinta de planos com transição de situação ligada a registro finalizado; o score 1–5 é só informativo. **Medida 2, atividades relacionadas:** registros por tipo de relação; é relatório, não meta.
- **Nível na cadeia de resultados:** sem decisão.

## 2. Contrato da métrica

| Campo | Decisão | Código | Teste existente | Evidência P1 | Em aberto |
|---|---|---|---|---|---|
| Definição | Planos distintos com transição no período (DEC-1) | `models_produtos.py::Plano`, `PlanoHistorico`, satélite `Planos` | `test_planos.py` | 7 planos; 0 linhas de histórico | Rodada de planos |
| Unidade | Plano distinto | `Planos` (uma linha por registro) | `test_indicadores_planos_integration.py` | — | — |
| Fonte | `PlanoHistorico` ligado a registro finalizado (DEC-1) | `Planos.save()` cria o histórico | `test_planos_save_cria_historico` | — | — |
| Operação | Contagem distinta de planos (DEC-1) | IEB: conta linhas do satélite; financiador: score do último | — | — | — |
| Momento da mudança | Catálogo muda na finalização ([D3](../decisoes/D3-planos-e-rascunho.md)); na validação, quando existir (DEC-39) | `Planos.save()` altera o catálogo já no rascunho | `test_planos_save_propaga_situacao_nova_para_catalogo` | — | — |
| Reabrir | Reversão segura (DEC-7) | não implementado | — | — | — |
| Base e meta | Regra de estado/contagem distinta pendente ([D5](../decisoes/D5-metas.md), DEC-36) | `Meta.base`, `Meta.meta` | — | — | Rodada de indicadores |
| Período | DEC-19 | IEB: igual a Pessoas; financiador: sem período | — | — | — |
| Estado | DEC-39 | financiador: sem filtro de status nem de soft-delete | — | — | — |
| Equivalência | DEC-21 | planos de financiador equivalentes não entram no IEB | — | 0 indicadores de financiador | — |

## 3. Caminho no código

1. Formulário: `static/ieb/js/v2/indicadores.js` (plano e nova situação).
2. Parse: `views/atividade_indicadores_parse.py::_parse_post_indicadores` (o ramo de financiador não grava planos).
3. Satélite: `views/atividade_indicadores_create.py::_criar_objetos_indicadores` → `models_produtos.py::Planos.save` (propaga para `Plano.situacao` e cria `PlanoHistorico`).
4. Apuração: `models_indicadores.py::Meta.realizado` (conta linhas de `Planos`); `MetaFinanciador.realizado` (score do último `Planos` por pk).
5. Consumidores: `views/dashboard_danida.py::dash_danida_view`, `views/dashboard_monitoramento.py::monitoramento_metas_view`.

## 4. Divergências (comportamento observado, não é regra)

- No IEB, a apuração conta linhas do satélite, e não planos distintos nem transições (DEC-1).
- No financiador, usa o score do último `Planos` por pk, sem filtro de status, de período nem de soft-delete.
- O formulário não grava planos de financiador.
- Planos de financiador equivalentes não entram no realizado IEB.
- `Planos.save()` altera o catálogo ainda no rascunho ([D3](../decisoes/D3-planos-e-rascunho.md)).
- P1: 0 linhas de histórico de planos.

## 5. Texto de orientação

Sem decisão. Depende da rodada de planos.

## 6. Testes e perguntas atendidas

- Testes: `test_planos.py`, `test_indicadores_planos_integration.py`.
- Perguntas: PC-01, PC-07 (destaques e relações com o resultado).
