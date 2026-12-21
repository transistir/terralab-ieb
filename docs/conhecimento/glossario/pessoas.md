# Glossário — pessoas, papéis e participação

Formato e campos: [CONVENCOES](../CONVENCOES.md#4-glossário). Nome no código verificado em 2026-11-16.

### G-PESSOA-DA-EQUIPE — Pessoa da equipe

- Definição: uma pessoa (cadastro hoje chamado "Equipe"). Vinculada a um projeto, pode registrar nele, e pode estar em vários projetos.
- Não confundir com: "equipe" como grupo de pessoas; G-PARTICIPACAO (beneficiários nas atividades).
- Nome no código: `Equipe` (pessoa), `EquipeProjeto` (vínculo), `MembroEquipe` (ligação com o usuário)
- Estado no sistema: existe (renomeação: planejada)
- Decisões: DEC-32
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-ASSESSOR — Assessor

- Definição: papel de quem registra as atividades nos projetos em que atua. Substitui o termo "técnico de campo".
- Não confundir com: G-COORDENADOR.
- Nome no código: não existe (hoje só há autor e admin)
- Estado no sistema: planejado
- Decisões: DEC-40
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-COORDENADOR — Coordenador de projeto

- Definição: papel de quem revisa e valida os registros do projeto, podendo alterá-los com auditoria. Pode haver mais de um por projeto.
- Não confundir com: coordenação de programa (só no cadastro) e coordenação geral (vê tudo).
- Nome no código: não existe
- Estado no sistema: planejado
- Decisões: DEC-40, DEC-39
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-PARTICIPACAO — Participação

- Definição: a presença de uma pessoa numa atividade. A medida de pessoas conta participações, não pessoas únicas. A contagem vem da feita na atividade, em geral pela lista de presença.
- Não confundir com: pessoa única (não há cadastro que identifique cada pessoa).
- Nome no código: `Pessoas.total_pessoas`
- Estado no sistema: existe
- Decisões: [D1a](../decisoes/D1a-pessoas.md), DEC-25
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada

### G-IEB-PART — IEB-PART

- Definição: indicador IEB de participantes de toda atividade. Coexiste com os indicadores específicos de pessoas e é exceção à regra do portfólio sem meta.
- Não confundir com: um indicador do tipo pessoas de um financiador.
- Nome no código: hoje é um dicionário virtual (id `-999`); o indicador real é planejado no A3
- Estado no sistema: planejado
- Decisões: DEC-6, DEC-24, [D4](../decisoes/D4-pessoas-virtual.md)
- Dono: Eduardo (gestor); institucional a definir
- Status: aprovada
