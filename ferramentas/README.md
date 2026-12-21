# Ferramentas

## Verificador da base de conhecimento

`verificar_conhecimento.py` confere a coerência de `docs/conhecimento/` e da skill `.github/skills/gestao-indicadores/SKILL.md`. Usa só a biblioteca padrão (Python 3.10 ou mais novo) e roda fora do Django e do container.

```bash
python3 ferramentas/verificar_conhecimento.py            # verifica; código de saída 1 se houver erro
python3 ferramentas/verificar_conhecimento.py --indice   # gera docs/conhecimento/INDEX.md e verifica
python3 -m unittest discover -s ferramentas/tests -t .   # testes do verificador
```

A saída de cada erro é `arquivo:linha: mensagem`. Rode a partir da raiz do repositório. A lista de arquivos rastreados vem do `git ls-files`, então **faça `git add` dos arquivos novos** antes de verificar.

### Regras

| # | Regra |
|---|---|
| 1 | Nome em `decisoes/` segue `<ID>-<slug>.md` (`D1a-…`, `DEC-15-…`), e o campo `ID` é igual ao prefixo |
| 2 | IDs únicos: decisões, `PC-NN` e `G-<SLUG>` |
| 3 | Cabeçalho da decisão completo e válido (Tipo, Status, Alcance, Data, aprovador, substituição recíproca, seções `## Decisão` e `## Histórico`) |
| 4 | Todo `DEC-NN`, `PC-NN` e `G-<SLUG>` citado existe; link para `decisoes/X-….md` traz `X` no texto |
| 5 | Links relativos apontam para arquivo existente e rastreado; âncoras batem com um título |
| 6 | Até 24 KB e 400 linhas por arquivo; skill até 160 linhas |
| 7 | Todo `.md` de `docs/conhecimento/` é alcançável a partir do `INDEX.md` |
| 8 | A skill não usa termos de ferramenta de fornecedor |
| 9 | Nenhum `.md` do escopo fica em disco sem estar rastreado |
| 10 | O stub `.claude/skills/gestao-indicadores/SKILL.md`, se existir como arquivo, tem o mesmo `name` e `description` da skill |

**Escopo:** todas as regras em `docs/conhecimento/` e na skill. Em `docs/conhecimento/levantamento/`, `docs/rev_nov26/` e `docs/referencia/` valem só os links e o rastreio (regras 5 e 9), e os arquivos do levantamento também precisam ser alcançáveis pelo INDEX (regra 7). Blocos de código (```` ``` ```` ou `~~~`) são ignorados nas regras 4 e 5; código inline não. Caminhos e âncoras com percent-encoding são decodificados. Links de referência (`[x][r]`) não são verificados. Arquivos `._*` (metadados do macOS) são ignorados.

### Módulos

- `verificar_conhecimento.py`: fachada, regras e linha de comando.
- `conhecimento_leitura.py`: constantes, `Erro` e leitura de Markdown e decisões.
- `conhecimento_indice.py`: geração do `INDEX.md`.

Convenções da base: `docs/conhecimento/CONVENCOES.md`.
