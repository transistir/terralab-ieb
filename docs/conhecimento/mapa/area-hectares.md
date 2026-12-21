# Ficha-piloto — Área (hectares)

Ficha no formato do [modelo](ficha-modelo.md). Entrega inicial da C2. Código verificado em 2026-11-16; evidência P1 de 2026-11-13 (`docs/rev_nov26/p1-estado-dados.md`, cópia anonimizada).

## 1. Identificação

- **Indicador(es):** indicadores IEB e de financiador do tipo `area`.
- **Arquétipo:** área, em dois tipos: **herdada** (contagem distinta de territórios, somando os hectares de cada um uma vez) e **de intervenção** (aditivo: soma dos hectares informados). O tipo é do indicador (DEC-16).
- **Nível na cadeia de resultados:** sem decisão por indicador.
- **Relacionado:** áreas protegidas (`AreasProtegidas`) guardam quantidade de territórios e hectares; a apuração atual usa a quantidade. Semântica em aberto.

## 2. Contrato da métrica

| Campo | Decisão | Código | Teste existente | Evidência P1 | Em aberto |
|---|---|---|---|---|---|
| Definição | Hectares de territórios alcançados (herdada) ou de intervenções (intervenção) (DEC-16) | `models_areas.py::Area` | `test_indicadores_area_fundos.py` | — | Outros tipos de área |
| Unidade | Hectare | `Area.total_ha` | idem | — | Quantidade × hectares em áreas protegidas |
| Fonte | Herdada: área dos territórios (TI, UC, PA, TUC). Intervenção: hectares informados | `Area.tis/ucs/pas/tucs`; `Area.ha_restrito` | `test_salvar_indicador_area_*` | 78 TIs com geometria; 0 UC/PA/TUC | — |
| Operação | Herdada: cada território uma vez, mesmo em várias atividades ([D1b](../decisoes/D1b-hectares.md)). Intervenção: soma. O cálculo segue o modo do indicador: restrito = intervenção; direto/indireto = herdada; um modo por indicador (DEC-16) | `Meta.realizado` (`SUM_MAP['area']`) soma `total_ha` por registro | — | — | Escopo da dedup por nível |
| Sobreposição | Áreas distintas que se sobrepõem são somadas integralmente, por enquanto (DEC-5) | — | — | — | Desconto de sobreposição (issue 15) |
| Base e meta | Regra na ficha (DEC-36) | `Meta.base`, `Meta.meta` | — | — | Agregação da herdada (contagem distinta) |
| Percentual | Avanço entre base e meta; provisória: `realizado ÷ (meta − base)`; agregado dos aditivos `Σ realizado ÷ (Σ meta − Σ base)` (DEC-18) | realizado ÷ meta | — | — | Fórmula definitiva por tipo (rodada de indicadores) |
| Período | DEC-19 | igual a Pessoas | — | — | — |
| Duplicidade | Território não se repete na herdada ([D1b](../decisoes/D1b-hectares.md)) | sem dedup | — | — | — |
| Estado | DEC-39 | só finalizado | — | — | — |
| Território | Só território alcançado conta (DEC-15, DEC-42) | — | — | 26 registros com local que casa com TI | Vínculo explícito |
| Verificação | Sem decisão | — | — | — | Meio de verificação por indicador |

## 3. Caminho no código

1. Formulário: `static/ieb/js/v2/indicadores.js` escolhe o modo pelas flags `desag_restrito`, `desag_direto` e `desag_indireto` de `models_indicadores.py::Indicador`.
2. Parse: `views/atividade_indicadores_parse.py::_parse_post_indicadores`.
3. Satélite: `views/atividade_indicadores_utils.py::_create_m2m_result` (criação) e `signals.py::recalcular_area` (recálculo quando os territórios mudam).
4. Apuração: `models_indicadores.py::Meta.realizado`.
5. Consumidores: `views/dashboard_danida.py::dash_danida_view`, `views/dashboard_monitoramento.py::monitoramento_metas_view`.

## 4. Divergências (comportamento observado, não é regra)

- O tipo é escolhido na tela, pelas flags, e o servidor não o valida.
- A criação **soma** `ha_restrito` com os territórios; o recálculo **substitui** pela `ha_restrito`. Exemplo: 500 ha + TI de 1.000 ha → 1.500 ha na criação e 500 ha depois de mudar os territórios. Orientação aprovada: calcular pelo tipo do indicador, nunca os dois juntos, a detalhar e revisar na rodada de indicadores (bloco K, K11; issue 13).
- A edição do registro recria os satélites.
- `Meta.realizado` soma `total_ha` por registro, então a mesma TI conta várias vezes ([D1b](../decisoes/D1b-hectares.md)).
- O único teste do caminho de criação congela a soma.
- O percentual ignora a base.
- Hoje, sem início na Meta, não há limite de período; com início, os registros posteriores ao prazo ficam de fora e não há aviso. A DEC-19 manda incluí-los, com aviso de entrada depois da meta.
- O cálculo de `total_ha` não olha as flags, e o cadastro aceita mais de um modo por indicador (DEC-16).

## 5. Texto de orientação

Sem decisão (DEC-36).

## 6. Testes e perguntas atendidas

- Testes: `test_indicadores_area_fundos.py`.
- Perguntas: PC-01, PC-04 (territórios em que o projeto atuou).
