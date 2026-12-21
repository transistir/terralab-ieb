#!/usr/bin/env bash
# P1 (Fase 2, issue #60) — passo 3 de 3: medir o estado dos dados.
#
# Roda cada consulta de src/ieb/sql/p1_estado_dados.sql (blocos `-- @@ nome`) sobre o
# banco anonimizado e imprime os resultados com cabeçalho. Somente leitura.
#
# Uso:
#   bash docker/scripts/p1_estado_dados.sh > /tmp/p1.txt
set -euo pipefail

cd "$(dirname "$0")/../.."
set -a; . ./.env; set +a
: "${POSTGRES_DB:?}"; : "${POSTGRES_USER:?}"

COMPOSE="docker compose -f docker-compose.yml"
[ -f docker-compose.dev.yml ] && COMPOSE="$COMPOSE -f docker-compose.dev.yml"
ALVO="${POSTGRES_DB}_prod_anon"
SQL=src/ieb/sql/p1_estado_dados.sql
TMP_DIR=$(mktemp -d)
trap 'rm -rf "$TMP_DIR"' EXIT

echo "# P1 — estado dos dados ($(date -u +%Y-%m-%dT%H:%MZ), banco ${ALVO})"

# Salva cada consulta em arquivo próprio para preservar todas as linhas.
awk -v dir="$TMP_DIR" '
    /^-- @@ / {
        nome = $3
        if (nome !~ /^[[:alnum:]_]+$/) {
            print "ERRO: nome de consulta inválido: " nome > "/dev/stderr"
            exit 1
        }
        indice++
        arquivo = sprintf("%s/%02d.sql", dir, indice)
        printf "%02d\t%s\n", indice, nome >> (dir "/consultas")
        next
    }
    indice > 0 { print > arquivo }
' "$SQL"

while IFS=$'\t' read -r indice nome; do
    echo
    echo "## ${nome}"
    $COMPOSE exec -T db psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$ALVO" < "$TMP_DIR/$indice.sql"
done < "$TMP_DIR/consultas"
