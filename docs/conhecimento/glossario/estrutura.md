# Glossário — estrutura do projeto

Termos da hierarquia de planejamento e da execução. Formato e campos: [CONVENCOES](../CONVENCOES.md#4-glossário). Nome no código verificado em 2026-11-16.

### G-PROGRAMA — Programa

- Definição: agrupamento institucional de projetos (ex.: um programa temático do IEB). A coordenação de programa fica registrada no cadastro do Programa, sem papel no sistema.
- Não confundir com: G-EIXO-TEMATICO (linha institucional usada como desagregação).
- Nome no código: `Programa`
- Estado no sistema: existe (coordenação no cadastro: planejado)
- Decisões: DEC-40
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-PROJETO — Projeto

- Definição: unidade central de gestão e de reporte a financiadores. Tem portfólio de indicadores, componentes e, pela DEC-19, a vigência (período geral de execução).
- Não confundir com: G-SUBPROJETO.
- Nome no código: `Projeto`
- Estado no sistema: existe (a vigência: planejado)
- Decisões: DEC-19, DEC-22, [D5](../decisoes/D5-metas.md)
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-SUBPROJETO — Subprojeto

- Definição: projeto menor dentro de outro, executado por organização parceira por subcontrato, monitorado pela mesma estrutura e dialogando com o projeto pai.
- Não confundir com: G-PROJETO; G-COMPONENTE.
- Nome no código: `Projeto.projeto_pai`
- Estado no sistema: existe (o campo); planejado (agregação para o pai)
- Decisões: DEC-34, DEC-21
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-COMPONENTE — Componente

- Definição: subdivisão do projeto que agrupa atividades.
- Não confundir com: G-SUBPROJETO.
- Nome no código: `Componente`
- Estado no sistema: existe
- Decisões: DEC-22, DEC-20
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-ATIVIDADE — Atividade

- Definição: ação planejada do catálogo do projeto. É a fonte da hierarquia projeto → componente → atividade e recebe as metas.
- Não confundir com: G-REGISTRO (a execução de uma atividade).
- Nome no código: `Atividade`
- Estado no sistema: existe
- Decisões: DEC-22, [D5](../decisoes/D5-metas.md), DEC-33
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-SUBATIVIDADE — Subatividade

- Definição: detalhamento operacional de uma atividade. Quando informada no registro, pertence à atividade do registro.
- Não confundir com: G-ATIVIDADE.
- Nome no código: `Subatividade`
- Estado no sistema: existe
- Decisões: DEC-22
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-REGISTRO — Registro de atividade

- Definição: o fato ocorrido: uma execução de atividade, com datas, locais, participantes, resultados (satélites) e anexos.
- Não confundir com: G-ATIVIDADE (o plano). Um registro aponta para uma atividade; uma atividade pode ter vários registros.
- Nome no código: `AtividadeRegistro`
- Estado no sistema: existe
- Decisões: DEC-39, DEC-19, DEC-10
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-SATELITE — Satélite de resultado

- Definição: tabela que guarda o resultado de um registro para um tipo de indicador (Pessoas, Área, Planos, Evento…), ligada a um indicador IEB ou a um de financiador.
- Não confundir com: G-INDICADOR.
- Nome no código: `Pessoas`, `Area`, `Planos`, `Evento` e os demais modelos com `_satellite_constraints`
- Estado no sistema: existe
- Decisões: DEC-6, DEC-23
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-EIXO-TEMATICO — Eixo temático

- Definição: uma das 4 grandes linhas institucionais do IEB (fortalecimento da sociedade civil; governança territorial e ambiental; defesa de direitos; economias da sociobiodiversidade). Serve de desagregação de alguns indicadores.
- Não confundir com: G-AREA-TEMATICA.
- Nome no código: `FOCO_CHOICES` e campos `foco` (a renomear para eixo temático)
- Estado no sistema: existe (com o nome "foco")
- Decisões: DEC-35
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-AREA-TEMATICA — Área temática

- Definição: detalhamento do recorte temático da atividade. A lista ainda será criada e não deve ser inventada.
- Não confundir com: G-EIXO-TEMATICO.
- Nome no código: `AreaTematica`, `AtividadeAreaTematica` (só no admin, sem uso)
- Estado no sistema: existe (sem lista; não usado)
- Decisões: DEC-35 (a lista está em aberto)
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada
