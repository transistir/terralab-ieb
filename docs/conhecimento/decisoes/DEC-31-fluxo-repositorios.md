# DEC-31 — Fluxo entre repositórios

- ID: DEC-31
- Tipo: processo
- Status: aprovada
- Data: 2026-11-14
- Aprovada por: Eduardo (gestor)
- Origem: [bloco F](../levantamento/bloco-f-revisao-plano.md) — RP1 e RP2; adendo 1 (https://github.com/transistir/terralab-ieb/issues/62#issuecomment-6875715655)
- Alcance: processo
- Substitui: —
- Substituída por: —
- Relacionadas: DEC-14

## Decisão

O desenvolvimento acontece em `epassarojr/terralab-ieb` (fork; PRs de feature contra `epassarojr:develop`) e em `transistir/terralab-ieb` (desenvolvimento em equipe, issues e planos). O consolidado é `iieb/terralab-ieb`. A promoção a cada nível é decidida pelo gestor. Nos PRs e commits do fork, a issue é citada sempre por extenso, `transistir/terralab-ieb#N`.

## Histórico

- 2026-11-14 — aprovada no adendo 1 ao plano da transistir/terralab-ieb#62.
- 2026-11-18 — complemento (revisão do PR transistir/terralab-ieb#64; origem: [bloco L](../levantamento/bloco-l-revisao-pr64.md)): o `transistir/terralab-ieb` é onde o código é consolidado e tem a integridade verificada antes de ir para o `iieb/terralab-ieb`. As mudanças feitas em `epassarojr/terralab-ieb` chegam ao `transistir/terralab-ieb` por PR, e o tamanho do PR (uma feature ou várias) é decidido caso a caso. Código e PRs de trabalho podem ficar em `epassarojr/terralab-ieb` e em `transistir/terralab-ieb`. Não há obrigação de enviar PRs do `transistir/terralab-ieb` ao `epassarojr/terralab-ieb`; o `epassarojr/terralab-ieb` pode trazer o `transistir/develop` para se manter atualizado. O `AGENTS.md` é o mesmo nos dois repositórios e não é editado em `epassarojr/terralab-ieb`; mudanças nele são propostas em `transistir/terralab-ieb`. Em toda esta decisão, 'fork' designa `epassarojr/terralab-ieb`; nada nela vale para outros forks.
- 2026-11-18 — retirada da Decisão a regra de fechamento à mão ("Sem permissão de escrita no `transistir`, a issue é fechada à mão depois do merge, ou pelo PR de promoção"): as issues do `transistir/terralab-ieb` fecham pela lógica do próprio `transistir`, descrita em https://github.com/transistir/terralab-ieb/issues/65#issuecomment-6988347398 e, depois da transistir/terralab-ieb#65, no `AGENTS.md` (origem: [bloco L](../levantamento/bloco-l-revisao-pr64.md), L9, L28 e L33).
