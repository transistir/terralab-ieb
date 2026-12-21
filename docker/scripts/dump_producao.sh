#!/usr/bin/env bash
# P0 (Fase 2, issue #60) — passo 1 de 3: gerar dump do banco de produção.
#
# Rodar NO SERVIDOR, dentro da pasta do projeto (ex.: /opt/terralab-ieb).
# Lê POSTGRES_* do .env e usa o serviço `db` do docker compose.
# Gera um arquivo .dump (formato custom do pg_dump) com dados BRUTOS:
# trate-o como dado pessoal até passar por restaurar_anonimizado.sh.
#
# Uso:
#   bash docker/scripts/dump_producao.sh [arquivo_saida]
set -euo pipefail
umask 077

cd "$(dirname "$0")/../.."
[ -f .env ] || { echo "ERRO: .env não encontrado em $(pwd)" >&2; exit 1; }
set -a; . ./.env; set +a
: "${POSTGRES_DB:?POSTGRES_DB ausente no .env}"
: "${POSTGRES_USER:?POSTGRES_USER ausente no .env}"

COMPOSE="docker compose -f docker-compose.yml"
[ -f docker-compose.https.yml ] && COMPOSE="$COMPOSE -f docker-compose.https.yml"

SAIDA="${1:-terralab_$(date +%Y%m%d_%H%M%S).dump}"

echo ">> pg_dump de ${POSTGRES_DB} para ${SAIDA}"
if [ -L "$SAIDA" ]; then
    echo "ERRO: o arquivo de saída não pode ser um link simbólico: ${SAIDA}" >&2
    exit 1
fi
if [ -e "$SAIDA" ]; then
    [ -f "$SAIDA" ] || { echo "ERRO: destino não é um arquivo regular: ${SAIDA}" >&2; exit 1; }
    chmod 600 "$SAIDA"
fi

SAIDA_DIR=$(dirname "$SAIDA")
SAIDA_BASE=$(basename "$SAIDA")
TEMPORARIO=$(mktemp "${SAIDA_DIR}/.${SAIDA_BASE}.tmp.XXXXXX")
trap 'rm -f "$TEMPORARIO"' EXIT

$COMPOSE exec -T db pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" -Fc --no-owner --no-acl > "$TEMPORARIO"
chmod 600 "$TEMPORARIO"
mv -f "$TEMPORARIO" "$SAIDA"
trap - EXIT

echo ">> gerado: $(du -h "$SAIDA" | cut -f1) em ${SAIDA}"
echo ">> copie para a máquina local (scp) e apague daqui depois:"
echo "   scp $(whoami)@$(hostname -f 2>/dev/null || hostname):$(pwd)/${SAIDA} ."
echo "   rm ${SAIDA}"
