#!/usr/bin/env bash
# P0 (Fase 2, issue #60) — passo 2 de 3: restaurar o dump localmente e anonimizar.
#
# Rodar NA MÁQUINA LOCAL, na pasta do projeto, com o docker compose de dev
# de pé. Cria um banco separado (<POSTGRES_DB>_prod_anon) no serviço `db`,
# restaura o dump nele e aplica anonimizar.sql. O banco de dev não é tocado.
#
# Uso:
#   bash docker/scripts/restaurar_anonimizado.sh caminho/para/arquivo.dump
set -euo pipefail

DUMP="${1:?informe o arquivo .dump}"
[ -f "$DUMP" ] || { echo "ERRO: $DUMP não existe" >&2; exit 1; }

cd "$(dirname "$0")/../.."
[ -f .env ] || { echo "ERRO: .env não encontrado em $(pwd)" >&2; exit 1; }
set -a; . ./.env; set +a
: "${POSTGRES_DB:?}"; : "${POSTGRES_USER:?}"

COMPOSE="docker compose -f docker-compose.yml"
[ -f docker-compose.dev.yml ] && COMPOSE="$COMPOSE -f docker-compose.dev.yml"
ALVO="${POSTGRES_DB}_prod_anon"
# O nome vai direto para DROP/CREATE DATABASE: só minúsculas, dígitos e _,
# no máximo 63 bytes (o PostgreSQL trunca além disso e o nome poderia
# coincidir com o banco de dev) e diferente do banco de origem.
if ! printf '%s' "$ALVO" | grep -Eq '^[a-z_][a-z0-9_]*$'; then
    echo "ERRO: nome de banco inválido: ${ALVO} (use só minúsculas, dígitos e _)." >&2
    exit 1
fi
if [ "${#ALVO}" -gt 63 ]; then
    echo "ERRO: ${ALVO} passa de 63 bytes, o limite do PostgreSQL; o nome seria truncado." >&2
    exit 1
fi
[ "$ALVO" != "$POSTGRES_DB" ] || { echo "ERRO: o banco anonimizado não pode ser o banco de origem." >&2; exit 1; }
PSQL="$COMPOSE exec -T db psql -v ON_ERROR_STOP=1 -U $POSTGRES_USER"

limpar_banco_em_falha() {
    codigo=$?
    trap - EXIT
    if [ "$codigo" -ne 0 ]; then
        echo "ERRO: falha no processamento; removendo o banco temporário ${ALVO}." >&2
        if ! $PSQL -d postgres -c "DROP DATABASE IF EXISTS \"${ALVO}\";"; then
            echo "ERRO: não foi possível remover ${ALVO}; ele pode conter dados pessoais brutos. Remova-o manualmente." >&2
        fi
    fi
    exit "$codigo"
}

echo ">> recriando banco ${ALVO}"
$PSQL -d postgres -c "DROP DATABASE IF EXISTS \"${ALVO}\";"
trap limpar_banco_em_falha EXIT
$PSQL -d postgres -c "CREATE DATABASE \"${ALVO}\";"
$PSQL -d "$ALVO" -c "CREATE EXTENSION IF NOT EXISTS postgis;"

echo ">> restaurando ${DUMP}"
$COMPOSE exec -T db pg_restore -U "$POSTGRES_USER" -d "$ALVO" --no-owner --no-acl < "$DUMP"

echo ">> anonimizando"
# -q suprime as tags (UPDATE n, COMMIT); só sobra o SELECT de verificação.
RESTANTES=$($PSQL -d "$ALVO" -qAt --single-transaction < src/ieb/sql/anonimizar.sql)
if [ -n "$RESTANTES" ]; then
    echo "ERRO: verificação encontrou dados pessoais restantes:" >&2
    echo "$RESTANTES" >&2
    exit 2
fi

trap - EXIT
echo ">> ok: banco ${ALVO} anonimizado."
echo ">> apague o dump bruto agora:  rm -P '${DUMP}'  (ou shred -u no Linux)"
echo ">> próximo passo:  bash docker/scripts/p1_estado_dados.sh > /tmp/p1.txt"
