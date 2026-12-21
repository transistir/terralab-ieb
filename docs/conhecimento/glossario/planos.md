# Glossário — planos territoriais

Formato e campos: [CONVENCOES](../CONVENCOES.md#4-glossário). Nome no código verificado em 2026-11-16. A rodada de planos (obrigatória antes do código da DEC-1) vai aprofundar estes termos.

### G-PLANO — Plano (catálogo)

- Definição: plano territorial ou de gestão acompanhado pelo projeto (PGTA, plano de adaptação, de manejo, de enfrentamento, de diagnóstico, outro), com situação atual.
- Não confundir com: G-PLANO-DE-METAS; o plano de implementação de uma issue.
- Nome no código: `Plano`
- Estado no sistema: existe
- Decisões: [D2](../decisoes/D2-planos.md), DEC-1
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-TRANSICAO-DE-PLANO — Transição de plano

- Definição: mudança de situação de um plano ligada a um registro finalizado (por exemplo, de proposto para adotado). É a medida 1 de planos. A situação no catálogo muda na finalização, e passará a mudar na validação.
- Não confundir com: o score 1–5, que é só informativo.
- Nome no código: `PlanoHistorico`; `Plano.SITUACAO_CHOICES`
- Estado no sistema: existe (a apuração atual conta linhas, não planos distintos)
- Decisões: DEC-1, DEC-7, [D3](../decisoes/D3-planos-e-rascunho.md)
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-TIPO-DE-RELACAO — Tipo de relação com o plano

- Definição: como o registro se relaciona com o plano: elaboração, revisão, implementação ou outro. Base da medida 2 de planos (atividades relacionadas), que é relatório e não meta.
- Não confundir com: G-TRANSICAO-DE-PLANO.
- Nome no código: não existe (`Planos.tipo_relacao` é planejado no A2)
- Estado no sistema: planejado
- Decisões: DEC-1
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada
