# docker/scripts — P0/P1 da Fase 2 (issue #60)

Cópia anonimizada de produção para medir o estado dos dados antes das
migrations. Três passos, três scripts. O agente de IA nunca acessa produção:
os passos 1 e 2 são executados pelo gestor.

| Passo | Onde | Comando | Resultado |
|---|---|---|---|
| 1 | servidor | `bash docker/scripts/dump_producao.sh` | `terralab_<data>.dump` (dados brutos, permissões `0600`; publicado só após exportação bem-sucedida) |
| 2 | local | `bash docker/scripts/restaurar_anonimizado.sh terralab_<data>.dump` | banco `<POSTGRES_DB>_prod_anon` no serviço `db`, anonimizado e verificado |
| 3 | local | `bash docker/scripts/p1_estado_dados.sh > /tmp/p1.txt` | medições para `docs/rev_nov26/p1-estado-dados.md` |

Depois do passo 2, apague o dump bruto (`rm -P` no macOS, `shred -u` no Linux).
Se a restauração, a anonimização ou a verificação falhar, o script tenta
remover o banco temporário para não deixar dados pessoais brutos disponíveis.
Se essa remoção também falhar, ele informa que o banco pode conter dados
pessoais e precisa ser removido manualmente antes de tentar novamente.

Os `.sql` ficam em `src/ieb/sql/` porque dependem do esquema do app e
são testados dentro do container; os `.sh` daqui só os executam via `psql`.

## O que `anonimizar.sql` remove e o que mantém

Remove: nomes, e-mails e senhas de usuários; nome e CPF da equipe; todos os
campos de `Indigena` (inclusive etnia); representantes, CNPJ e endereço de
organizações indígenas; coordenadores; textos livres dos registros;
sessões, log do admin e resultados do Celery.

Mantém: toda a estrutura relacional, status e datas dos registros,
`local` (necessário para o backfill de TI), nomes de projetos, atividades,
organizações, planos e territórios.

Coberto por `src/ieb/tests/test_scripts_p0_anonimizacao.py`, que também
garante que as consultas de `p1_estado_dados.sql` executam no esquema atual.
`src/ieb/tests/test_scripts_p1_estado_dados.py` valida o script shell: cada uma
das nove consultas multilinha é enviada inteira ao `psql`, e uma falha
interrompe a geração do relatório.
