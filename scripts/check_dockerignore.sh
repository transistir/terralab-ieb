#!/usr/bin/env bash
# Checagem do contexto de build Docker sem segredos (Issue #76).
#
# Propósito: provar que o .dockerignore versionado impede que .git, .env*,
# chaves de deploy, backups, dumps, metadados de agentes e volumes de
# runtime entrem no CONTEXTO de build — e que nada necessário (src, docker,
# requirements) seja excluído por padrão largo demais.
#
# Uso:
#   bash scripts/check_dockerignore.sh                # .dockerignore da working tree
#   bash scripts/check_dockerignore.sh ARQUIVO        # substitui só o .dockerignore da raiz
#
# Exit codes: 0 = OK; 1 = violação; 2 = uso, ambiente ou builder
# (fora de repo, arquivo ilegível/diretório, mktemp/cat/git/find quebrados,
# docker build sem Docker/BuildKit/suporte a -o type=local, ou export sem
# ctx/). Falha de produtor nunca é mascarada: checagem incompleta sai
# com 2, nunca com OK. Ausência do .dockerignore da raiz NÃO é erro de
# leitura: é contexto sem exclusões — o script segue para o build e a
# regra A falha (caso do develop antes da correção).
#
# Porquê do build descartável: o que o .dockerignore filtra é o contexto
# enviado ao daemon, não a árvore; a única prova real é construir com
# `FROM scratch` + `COPY . /ctx/` e exportar o resultado com
# `-o type=local` para inspecionar exatamente o que o daemon recebeu.
# Nada é escrito no checkout real: os canários vivem num mktemp novo a
# cada execução, apagado pelo trap.
#
# Sintaxe ≠ .gitignore: o padrão é ancorado na raiz do contexto — sem "/"
# casa SÓ na raiz; **/ é necessário para casar em qualquer profundidade;
# vale a última regra que casar. Por isso cada família sensível de F
# aparece na raiz E em subdiretório (regra A): os canários aninhados só
# ficam fora do contexto se os padrões **/ de verdade estiverem lá.
#
# Limites (o que a checagem no runner não vê): `<Dockerfile>.dockerignore`
# tem precedência sobre o arquivo da raiz no BuildKit e é coberto pela
# regra E; o conteúdo do CONTAINER rodando é coberto pela T2
# (src/ieb/tests/test_imagem_docker.py, volumes podados da varredura) e a
# inspeção da imagem por ID pela T5.5 no servidor (plano #76).

set -euo pipefail

unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_COMMON_DIR \
      GIT_OBJECT_DIRECTORY GIT_TEMPLATE_DIR GIT_CONFIG_PARAMETERS \
      GIT_CONFIG_COUNT

if [ "$#" -gt 1 ]; then
    echo "Uso: bash scripts/check_dockerignore.sh [ARQUIVO_DOCKERIGNORE]" >&2
    exit 2
fi
OVERRIDE=${1:-}

RAIZ=$(git rev-parse --show-toplevel 2>/dev/null) || {
    echo "ERRO interno: fora de um repositório git" >&2
    exit 2
}
# Basta ser legível e não ser diretório — /dev/null é aceito de propósito:
# a mutação "sem .dockerignore" tem de dar violação (1), não erro de uso (2).
if [ -n "$OVERRIDE" ] && { [ ! -r "$OVERRIDE" ] || [ -d "$OVERRIDE" ]; }; then
    echo "ERRO interno: arquivo ilegível ou é diretório: $OVERRIDE" >&2
    exit 2
fi

# --- Temporários (nunca escreve no checkout real) ---------------------------
# Inicializados ANTES do trap: com set -u, se um mktemp seguinte falhar o
# trap não pode bater em variável não definida (isso vazaria o sandbox e
# ainda corrompia o exit code — provado com mktemp simulado a falhar).
SANDBOX= OUT= TMP=
if ! SANDBOX=$(mktemp -d); then
    echo "ERRO interno: mktemp -d (sandbox) falhou (TMPDIR não escrevível?)" >&2
    exit 2
fi
trap 'rm -rf "$SANDBOX" "$OUT" "$TMP"' EXIT
if ! OUT=$(mktemp -d); then
    echo "ERRO interno: mktemp -d (export) falhou" >&2
    exit 2
fi
if ! TMP=$(mktemp); then
    echo "ERRO interno: mktemp (rascunho) falhou" >&2
    exit 2
fi

# --- .dockerignore em prova: override ou o da working tree ------------------
if [ -n "$OVERRIDE" ]; then
    if ! cat -- "$OVERRIDE" > "$SANDBOX/.dockerignore"; then
        echo "ERRO interno: falha ao ler $OVERRIDE" >&2
        exit 2
    fi
elif [ -f "$RAIZ/.dockerignore" ]; then
    if ! cat -- "$RAIZ/.dockerignore" > "$SANDBOX/.dockerignore"; then
        echo "ERRO interno: falha ao ler .dockerignore da raiz" >&2
        exit 2
    fi
fi

# --- Regra A: canários que NÃO podem chegar ao contexto ---------------------
# Cada família de F (.git, .env*, .gh_deploy_key*, *.bak*, *.dump*,
# db.sqlite3, .claude, .hermes) na raiz E em subdiretório, mais UM canário
# POR linha das seções 1–3 do .dockerignore (exclusões independentes:
# arquivo comum dentro de __pycache__ isola **/__pycache__; .pyc/.pyo/.pyd
# FORA de __pycache__ isolam **/*.py[cod]; .vscode/.idea/.coverage/htmlcov/
# .pytest_cache na raiz ou em src, cada um só excluído pela própria linha).
CANARIOS=(
    .git/HEAD src/ieb/.git/HEAD
    .env .env.bak-issue55 .env.prod.bak-20261118
    src/.env.bak docker/.env src/ieb_project/.env.local
    .gh_deploy_key .gh_deploy_key.pub
    docker/.gh_deploy_key docker/scripts/.gh_deploy_key.pub
    x.bak src/ieb_project/settings.py.bak-1
    terralab_20261118_120000.dump .terralab_x.dump.tmp.AbC123
    docker/scripts/terralab_x.dump
    db.sqlite3 src/db.sqlite3
    .claude/settings.local.json src/.claude/x
    .hermes/x docker/.hermes/x
    media/x staticfiles/x
    .vscode/x .idea/x
    .coverage htmlcov/x
    src/.pytest_cache/x
    src/ieb/__pycache__/x src/ieb/__pycache__/x.pyc
    src/ieb/x.pyc src/ieb/x.pyo src/ieb/x.pyd
    scripts/infra_local.sh
    src/.DS_Store src/x.swp src/x.swo
)
for c in "${CANARIOS[@]}"; do
    if ! { mkdir -p "$SANDBOX/$(dirname "$c")" && : > "$SANDBOX/$c"; }; then
        echo "ERRO interno: falha ao criar canário $c no sandbox" >&2
        exit 2
    fi
done

# --- Regra B (controle negativo): o contexto precisa manter a árvore útil ---
# Tudo rastreado em src, docker, Dockerfile e requirements.txt, mais os dois
# scripts de monitoramento usados pelos testes no container (a negação
# !scripts/ do .dockerignore tem de vencer o scripts/*), mais o fixture de
# dados (caminho padrão de setup_dados_dev_danida e importar_atividades_dinamarca).
if ! git -C "$RAIZ" ls-files -z -- src docker Dockerfile requirements.txt \
        scripts/check_tls_expiry.py scripts/check_certbot_container.sh > "$TMP"; then
    echo "ERRO interno: git ls-files falhou" >&2
    exit 2
fi
if ! mapfile -d '' -t MANTER < "$TMP"; then
    echo "ERRO interno: mapfile (ls-files) falhou" >&2
    exit 2
fi
MANTER+=(data/danida/atividades.json)
for m in "${MANTER[@]}"; do
    if ! { mkdir -p "$SANDBOX/$(dirname "$m")" && : > "$SANDBOX/$m"; }; then
        echo "ERRO interno: falha ao criar $m no sandbox" >&2
        exit 2
    fi
done

# --- Build descartável: exporta exatamente o que o daemon recebeu -----------
# FROM scratch: sem rede, sem imagem publicada. Saída silenciada; stderr vai
# para arquivo para o diagnóstico do exit 2 (builder sem BuildKit ou sem -o).
if ! printf 'FROM scratch\nCOPY . /ctx/\n' \
        | DOCKER_BUILDKIT=1 docker build -q -f - \
            -o "type=local,dest=$OUT" "$SANDBOX" > /dev/null 2> "$TMP"; then
    echo "ERRO interno: docker build do contexto descartável falhou — o builder precisa de Docker com BuildKit e suporte a -o type=local:" >&2
    sed 's/^/  /' "$TMP" >&2
    exit 2
fi
if [ ! -d "$OUT/ctx" ]; then
    echo "ERRO interno: export do contexto não produziu $OUT/ctx" >&2
    exit 2
fi

VIOL=0

# --- Regra A: nenhum canário pode ter chegado ao contexto -------------------
# As regras olham SÓ $OUT/ctx: olhar $OUT daria verde sempre (o export cria
# outros arquivos fora de ctx/).
for c in "${CANARIOS[@]}"; do
    if [ -e "$OUT/ctx/$c" ]; then
        echo "VIOLAÇÃO [A] (Issue #76): $c chegou ao contexto de build" >&2
        VIOL=1
    fi
done

# --- Regra B: o contexto precisa manter o que runtime e testes usam ---------
for m in "${MANTER[@]}"; do
    if [ ! -e "$OUT/ctx/$m" ]; then
        echo "VIOLAÇÃO [B] (Issue #76): $m sumiu do contexto de build" >&2
        VIOL=1
    fi
done

# --- Regra E: nenhum *.dockerignore além do da raiz -------------------------
# No BuildKit, <Dockerfile>.dockerignore (Dockerfile.dockerignore dos
# serviços django/celery/celery-beat e docker/certbot/Dockerfile.dockerignore
# do compose HTTPS) tem precedência sobre o arquivo da raiz — um deles
# reintroduziria segredos sem a checagem da raiz perceber.
if ! find "$RAIZ" -name '*.dockerignore' -not -path '*/.git/*' -print > "$TMP"; then
    echo "ERRO interno: find (*.dockerignore) falhou" >&2
    exit 2
fi
while IFS= read -r achado; do
    if [ "$achado" != "$RAIZ/.dockerignore" ]; then
        echo "VIOLAÇÃO [E] (Issue #76): $(printf '%q' "$achado") — *.dockerignore extra tem precedência sobre o da raiz no BuildKit" >&2
        VIOL=1
    fi
done < "$TMP"

if [ "$VIOL" -eq 1 ]; then
    exit 1
fi
echo "OK (Issue #76): ${#CANARIOS[@]} canários sensíveis fora do contexto de build, ${#MANTER[@]} caminhos versionáveis presentes, nenhum *.dockerignore extra"
