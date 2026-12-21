# Glossário — território e área

Formato e campos: [CONVENCOES](../CONVENCOES.md#4-glossário). Nome no código verificado em 2026-11-16.

### G-LOCAL-DA-ATIVIDADE — Local da atividade

- Definição: onde a atividade ocorreu. Pode haver vários. Fora de TI, é texto livre. Não conta como alcance.
- Não confundir com: G-TERRITORIO-ALCANCADO.
- Nome no código: `AtividadeRegistro.local` (texto, um só)
- Estado no sistema: existe (vários locais: planejado)
- Decisões: DEC-15, DEC-42
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-TERRITORIO-ALCANCADO — Território alcançado

- Definição: território que o resultado alcançou, com vínculo explícito ao registro ou ao resultado. Só ele conta como realizado territorial.
- Não confundir com: G-LOCAL-DA-ATIVIDADE; o território do planejamento (ProjetoTI/AtividadeTI), que nunca é evidência.
- Nome no código: não existe como vínculo do registro (os satélites de área ligam territórios ao resultado)
- Estado no sistema: planejado
- Decisões: DEC-15, DEC-42
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-AREA-HERDADA — Área herdada

- Definição: tipo de indicador de área que soma os hectares dos territórios relacionados (TI, UC, PA, TUC), contando cada território uma vez.
- Não confundir com: G-AREA-DE-INTERVENCAO.
- Nome no código: `Area` com `tis`/`ucs`/`pas`/`tucs`; flags `desag_direto`/`desag_indireto`
- Estado no sistema: existe (o tipo não é validado no servidor)
- Decisões: DEC-16, [D1b](../decisoes/D1b-hectares.md), DEC-5
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-AREA-DE-INTERVENCAO — Área de intervenção

- Definição: tipo de indicador de área em que se informam os hectares de cada intervenção, que somam até a meta, mesmo várias no mesmo território.
- Não confundir com: G-AREA-HERDADA.
- Nome no código: `Area.ha_restrito`; flag `desag_restrito`
- Estado no sistema: existe (o cálculo diverge entre criação e recálculo)
- Decisões: DEC-16
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada
