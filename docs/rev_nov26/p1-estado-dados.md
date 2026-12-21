# P1 — Estado dos dados da cópia de produção

> **Executado em:** 13 de novembro de 2026, 14:41 UTC
> **Banco consultado:** `terralab_prod_anon`, cópia restaurada e anonimizada localmente
> **Origem:** gestor confirmou que o dump corresponde ao banco de produção esperado.
> **Método:** nove consultas somente leitura de `src/ieb/sql/p1_estado_dados.sql`.

## Resultados

### Volumes

| Entidade/estado | Linhas |
|---|---:|
| Projetos | 1 |
| Componentes | 7 |
| Atividades | 20 |
| Indicadores IEB | 14 |
| Indicadores de financiador | 0 |
| Metas IEB | 23 |
| Metas de financiador | 0 |
| Registros de atividade, total | 36 |
| Registros finalizados ativos | 21 |
| Rascunhos ativos | 8 |
| Registros soft-deleted | 7 |
| Terras Indígenas | 78 |
| Terras Indígenas com geometria | 78 |
| UC / PA / TUC | 0 / 0 / 0 |
| Planos / histórico de planos | 7 / 0 |
| Indígenas / aldeias | 0 / 0 |
| Usuários / membros de equipe | 36 / 33 |

### Anomalias e dependências do plano

| Consulta | Resultado |
|---|---|
| Satélites órfãos (indicador IEB e financiador nulos) | 14 linhas em `Pessoas`; 0 nas outras 14 tabelas |
| Classificação das linhas órfãs de `Pessoas` | Todas classificadas como `virtual`: 13 linhas em registros finalizados ativos, totalizando 308 participações; 1 linha em rascunho soft-deleted, totalizando 16 |
| Códigos de indicador duplicados | 0 |
| Metas IEB ou de financiador com período sobreposto | 0 |
| `local` associado a TI existente | 17 registros finalizados e 9 rascunhos |
| `local` sem o padrão reconhecido de TI | 4 registros finalizados e 6 rascunhos |
| Registros com relações projeto/componente/atividade incoerentes | 0 |
| Registros finalizados sem qualquer satélite `Pessoas` | 1; verificação adicional confirmou que a atividade tem uma meta de indicador do tipo `pessoas` |

## Leitura e encaminhamentos

1. **A3 — participantes:** as 14 linhas órfãs observadas estão classificadas como virtuais e são candidatas ao indicador real `IEB-PART`. O tratamento deve preservar o estado soft-deleted da linha antiga; suas 16 participações não podem entrar na apuração. Confirmar o comportamento da migration e cobri-lo em teste antes de aplicá-la.
2. **A1 — finalizado sem `Pessoas`:** a consulta inicial conta qualquer finalizado sem satélite. Uma verificação adicional confirmou que o único registro encontrado pertence a uma atividade com meta de indicador do tipo `pessoas`. O gestor confirmou que o registro de ID `34` (atividade `5` na cópia anonimizada) é real, não um teste, e que os participantes deveriam ter sido informados. O preenchimento fica pendente até que o gestor localize a informação; não criar valores presumidos nem alterar o histórico automaticamente. Quando a informação verificável estiver disponível, corrigir o registro de forma auditável.
3. **B1 — vínculo com TI:** há 26 registros com padrão que casa com uma TI existente, candidatos ao backfill automático. Os 10 sem padrão devem permanecer sem atribuição automática; o local pode ser texto livre ou exigir decisão manual.
4. **A5 e DEC-6:** esta cópia não apresenta sobreposição de metas nem códigos duplicados. As constraints continuam úteis para impedir reincidência, mas não há deduplicação identificada como pré-requisito neste conjunto.
5. **Financiadores:** não há indicadores nem metas de financiador nesta cópia; os caminhos e constraints de financiador não foram exercitados por estes dados reais.

## Limites e estado operacional

- As consultas foram executadas com sucesso contra a cópia local anonimizada; nenhum identificador individual foi incluído neste relatório.
- Os totais refletem o estado no momento da execução; não são uma garantia sobre alterações posteriores na origem.
- A cópia mantém nomes de catálogos e relações necessários à análise. O relatório deve continuar com acesso controlado.
- O gestor confirmou a remoção do dump bruto do servidor e da máquina local. A cópia anonimizada permanece local e deve continuar com acesso controlado.
- Nenhuma migration ou alteração dos dados da cópia foi feita durante a medição.
