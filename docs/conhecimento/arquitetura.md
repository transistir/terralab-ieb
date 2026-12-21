# Arquitetura do conhecimento — Terralab-IEB

Visão geral de como o conhecimento do domínio está organizado, para que serve e como evolui. Antes em `docs/rev_nov26/arquitetura-conhecimento-indicadores.md` (registro de status de 2026-11-13); reorganizado por IDs na issue transistir/terralab-ieb#62. Regras de forma: [CONVENCOES](CONVENCOES.md). Porta de entrada: [INDEX](INDEX.md).

## 1. Para que serve

O conhecimento serve a dois fins, com a mesma fonte:

1. **Desenvolvimento:** orientar o que o código deve fazer. Uma mudança de apuração, formulário ou painel só acontece com a regra aprovada (decisão) e o contrato da métrica (ficha).
2. **Monitoramento:** sustentar o olhar vivo da coordenação e o apoio aos relatórios para financiadores (DEC-28), inclusive narrativas assistidas por IA, que recebem só agregados e textos sem nomes (DEC-41).

Princípio: **código demonstra o que o sistema faz, não prova que a regra está correta.** Decisão do gestor, comportamento do código, teste, evidência de dados e hipótese ficam sempre separados ([CONVENCOES, §5](CONVENCOES.md#5-tipos-de-conhecimento-e-autoria)).

## 2. Camadas

| Camada | Onde | Papel |
|---|---|---|
| Método | skill `.github/skills/gestao-indicadores/SKILL.md` | Como trabalhar: carregar contexto por IDs, separar fato de decisão, perguntar ao gestor |
| Decisões | [decisoes/](INDEX.md#decisões) | Regra vigente, uma por arquivo, com status e origem. Fonte única |
| Glossário | [glossario/](INDEX.md#glossário) | Termos com definição, "não confundir com", nome no código e estado no sistema |
| Relações | [relacoes.md](relacoes.md) | Uma linha por relação entre entidades, com cardinalidade e estado |
| Mapa e fichas | [mapa/](mapa/ficha-modelo.md) | Contrato de cada métrica e caminho conceito → código; único lugar do comportamento observado |
| Perguntas | [perguntas/](perguntas/perguntas-competencia.md) | O que o sistema precisa responder; critério de completude |
| Impacto no plano | [impacto-fase2.md](impacto-fase2.md) | Cruzamento das decisões com o plano da Fase 2 |
| Origem | [levantamento/](INDEX.md#levantamento-registro-de-origem-não-normativo) | Respostas literais do gestor; não é regra vigente |
| Referência | `docs/referencia/` | Documentos de apoio antigos; não normativos |
| Evidência de dados | `docs/rev_nov26/p1-estado-dados.md` | Medição numa cópia anonimizada; não generaliza além dela |

Os planos de implementação vivem nas issues (DEC-30). O fluxo entre repositórios está na DEC-31.

## 3. Fluxo

```text
realidade da gestão dos projetos
        ↓ rodada de elaboração com o gestor (DEC-48; CONVENCOES §9)
levantamento (respostas literais)
        ↓ consolidação
decisões + glossário + relações + fichas + perguntas
        ↓ verificador e checklist de PR
issue → plano na issue → código e testes alinhados às decisões
```

## 4. Mapa conceitual

O mapa detalhado está em [relacoes.md](relacoes.md). Em resumo:

```text
Programa ─ agrupa ─ Projeto ─ contém ─ Subprojeto (DEC-34)
Projeto ─ divide-se em ─ Componente ─ agrupa ─ Atividade ─ detalha-se em ─ Subatividade (DEC-22)
Projeto ─ habilita ─ Portfólio de indicadores (DEC-24)
Atividade ─ recebe ─ Meta (base, alvo, período) ─ versionada no Plano de metas (D5, DEC-37)
Atividade ─ executada em ─ Registro ─ rascunho → finalizado → validado (DEC-39)
Registro ─ gera ─ Satélite de resultado ─ mede ─ Indicador IEB ou de financiador (DEC-6, DEC-21)
Registro ─ ocorre em ─ Local(is) ≠ Território alcançado (DEC-15, DEC-42)
Organização ─ papel (executora, parceira, beneficiária) ─ Projeto/Atividade (DEC-33)
Projeto ─ tem ─ Período de reporte ─ guarda ─ Reportado (DEC-38)
```

## 5. Relação com o código

O comportamento observado no código e as divergências com as decisões ficam nas fichas do [mapa](mapa/ficha-modelo.md) e na seção 2 do [impacto-fase2](impacto-fase2.md#2-comportamento-observado-no-código). Este arquivo não repete esses detalhes.

## 6. Maturidade

| Frente | Estado em 2026-11-16 | Próximo passo |
|---|---|---|
| Decisões | 65 decisões no registro, com status e origem | Rodadas de elaboração na ordem da Q20 (bloco J) |
| Glossário e relações | Mínimo: termos dos pilotos e os que confundem | Ampliar a cada rodada; dono institucional a definir |
| Fichas (C2) | Modelo e 3 pilotos (Pessoas, Área/hectares, Planos) | Fichas dos demais tipos; validação do consultor antes do C1 |
| Perguntas | PC-01 a PC-08 validadas; PC-09 a PC-12 a confirmar | Traçar cada pergunta no mapa |
| Validação institucional | Com o gestor; conferência com coordenador(es) e assessor(es) planejada (bloco J, Q18) | Sessão com coordenadores |

## 7. Questões em aberto

As decisões `a confirmar` e `adiada`, e as seções "Em aberto" de cada decisão, estão listadas no [INDEX](INDEX.md#decisões). As rodadas futuras, na ordem aprovada (bloco J, Q20): indicadores atuais e equivalências → modelo de relatório → planos → qualitativo → organizações → eventos × pessoas → subprojetos.

## 8. Pilotos e C2

Os três indicadores-piloto são **Pessoas** (aditivo), **Área/hectares** (área, herdada ou de intervenção) e **Planos** (estado e contagem distinta), escolhidos pelo gestor (bloco F, Q1). A matriz de contrato é a [ficha-modelo](mapa/ficha-modelo.md).

**C2:** entrega inicial com o modelo e as 3 fichas-piloto; a C2 continua aberta; o gate do C1 e a validação do consultor continuam valendo.

## 9. Fontes de apoio

- [Avaliação do plano, engenharia do conhecimento e LLM local](../referencia/avaliacao-plano-e-graphrag.md): método mais amplo (glossário governado, fichas, mapa, perguntas de competência). Referência, não normativa.
- [Diagnóstico da Fase 1](../rev_nov26/fase1-diagnostico-consolidado.md) e [plano da Fase 2](../rev_nov26/fase2-plano.md): origem das decisões legadas.
