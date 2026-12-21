#!/usr/bin/env bash
# Checagem de higiene do .gitignore para segredos (Issue #72).
#
# Propósito: provar que backups do .env e a chave privada de deploy nunca
# aparecem como untracked, nunca entram no índice via `git add -A` e não
# estão rastreados — avaliando o .gitignore versionado do commit.
#
# Uso:
#   bash scripts/check_gitignore_secrets.sh                  # .gitignore da working tree (+ subdiretórios rastreados)
#   bash scripts/check_gitignore_secrets.sh ARQUIVO          # substitui só o .gitignore da raiz
#
# Exit codes: 0 = OK; 1 = violação; 2 = uso, ambiente ou falha interna
# (fora de repo, arquivo inexistente, sandbox contaminado, mktemp/git/cp/
# grep/mapfile quebrados). Falha de produtor (git ls-files/status/diff,
# grep com rc>1, mapfile sem entrada) nunca é mascarada: checagem
# incompleta sai com 2, nunca com OK.
#
# Porquê do sandbox: nada pode ser escrito no checkout real. Todo o teste
# roda num repositório temporário (`git init --template=`), sem config de
# sistema, sem config global e com core.excludesFile=/dev/null, onde os
# .gitignore rastreados são reproduzidos nos mesmos caminhos.
#
# Limites (o que a checagem no runner não vê): .git/info/exclude,
# core.excludesFile e .gitignore NÃO rastreados do estado local do
# servidor. Pelas regras do gitignore(5), exclude e excludesFile só
# acrescentam ignores; um .gitignore local não rastreado pode des-ignorar
# e é coberto pela checagem do operador com `git status --porcelain
# --untracked-files=all` na árvore real.

set -euo pipefail

unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE GIT_COMMON_DIR \
      GIT_OBJECT_DIRECTORY GIT_TEMPLATE_DIR GIT_CONFIG_PARAMETERS \
      GIT_CONFIG_COUNT

if [ "$#" -gt 1 ]; then
    echo "Uso: bash scripts/check_gitignore_secrets.sh [ARQUIVO_GITIGNORE]" >&2
    exit 2
fi
OVERRIDE=${1:-}

RAIZ=$(git rev-parse --show-toplevel 2>/dev/null) || {
    echo "ERRO interno: fora de um repositório git" >&2
    exit 2
}
if [ -n "$OVERRIDE" ] && [ ! -f "$OVERRIDE" ]; then
    echo "ERRO interno: arquivo não encontrado: $OVERRIDE" >&2
    exit 2
fi

# --- Sandbox (nunca escreve no checkout real) -------------------------------
if ! SANDBOX=$(mktemp -d); then
    echo "ERRO interno: mktemp -d falhou (TMPDIR não escrevível?)" >&2
    exit 2
fi
trap 'rm -rf "$SANDBOX"' EXIT

if ! GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null git init -q --template= "$SANDBOX"; then
    echo "ERRO interno: git init do sandbox falhou" >&2
    exit 2
fi
if [ -s "$SANDBOX/.git/info/exclude" ]; then
    echo "ERRO interno: sandbox herdou excludes (info/exclude não vazio)" >&2
    exit 2
fi
sbgit() {
    GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null \
        git -C "$SANDBOX" -c core.excludesFile=/dev/null "$@"
}

# Comparação "contém linha exata?" que separa os códigos do grep: 0 =
# achou; 1 = não achou; qualquer outro rc (grep ausente/quebrado, ex. 127
# ou 2) é falha de AMBIENTE, não ausência de correspondência — tratá-la
# como "não achou" deixaria a regra A/B em OK falso ou em violação falsa.
# O texto chega por here-string, nunca por pipe: com pipefail, um SIGPIPE
# do produtor viraria falso negativo. Sem eval, padrão fixo (-qxF) e "--".
grep_contem() {  # $1 = linha exata procurada; $2 = texto multilinha
    local rc=0
    grep -qxF -- "$1" <<<"$2" || rc=$?
    if [ "$rc" -gt 1 ]; then
        echo "ERRO interno: grep falhou (rc=$rc)" >&2
        exit 2
    fi
    return "$rc"
}

# --- Reproduz todos os .gitignore rastreados, nos mesmos caminhos -----------
# A saída do git vai para arquivo DENTRO de .git do sandbox (na work tree
# apareceria como `?? gis.lst` e entraria no índice via add -A) e o rc é
# verificado: substituição de processo mascararia a falha do produtor e
# uma checagem incompleta terminaria em OK.
if ! git -C "$RAIZ" ls-files -z -- ':(glob)**/.gitignore' > "$SANDBOX/.git/72-gis.lst"; then
    echo "ERRO interno: git ls-files (.gitignore rastreados) falhou" >&2
    exit 2
fi
if ! mapfile -d '' -t GIS < "$SANDBOX/.git/72-gis.lst"; then
    echo "ERRO interno: mapfile (gis.lst) falhou" >&2
    exit 2
fi
for g in "${GIS[@]}"; do
    if [ -f "$RAIZ/$g" ]; then
        if ! { mkdir -p "$SANDBOX/$(dirname "$g")" && cp -- "$RAIZ/$g" "$SANDBOX/$g"; }; then
            echo "ERRO interno: falha ao reproduzir $g no sandbox" >&2
            exit 2
        fi
    fi
done
if [ -n "$OVERRIDE" ]; then
    if ! cp -- "$OVERRIDE" "$SANDBOX/.gitignore"; then
        echo "ERRO interno: falha ao copiar $OVERRIDE para o sandbox" >&2
        exit 2
    fi
fi

# --- Listas fixas ------------------------------------------------------------
SENSIVEIS=(.env .env.bak .env.bak-issue55 .env.prod.bak .env.prod.bak-20261118
           .gh_deploy_key .gh_deploy_key.pub src/.env.bak)
VERSIONAVEIS=(.env.example scripts/check_tls_expiry.py
              scripts/check_certbot_container.sh scripts/check_gitignore_secrets.sh
              scripts/check_dockerignore.sh)
for f in "${SENSIVEIS[@]}" "${VERSIONAVEIS[@]}"; do
    if ! { mkdir -p "$SANDBOX/$(dirname "$f")" && : > "$SANDBOX/$f"; }; then
        echo "ERRO interno: falha ao criar $f no sandbox" >&2
        exit 2
    fi
done

VIOL=0
report() { echo "ERRO (Issue #72): $1 — $2" >&2; VIOL=1; }

# --- Regra A: sensível apareceria como untracked ----------------------------
if ! STATUS=$(sbgit status --porcelain --untracked-files=all); then
    echo "ERRO interno: git status no sandbox falhou" >&2
    exit 2
fi
for nome in "${SENSIVEIS[@]}"; do
    if grep_contem "?? $nome" "$STATUS"; then
        diag=$(sbgit check-ignore -v -- "$nome" 2>/dev/null || echo "(nenhuma regra casa)")
        report "[A] $nome" "apareceria como untracked; diagnóstico: $diag"
    fi
done

# --- Regra B (controle negativo): versionável seria ignorado ----------------
for nome in "${VERSIONAVEIS[@]}"; do
    if ! grep_contem "?? $nome" "$STATUS"; then
        diag=$(sbgit check-ignore -v -- "$nome" 2>/dev/null || echo "(nenhuma regra casa)")
        report "[B] $nome" "seria ignorado; diagnóstico: $diag"
    fi
done

# --- Regra D: `git add -A` não pode levar sensível nem perder versionável ---
if ! sbgit add -A; then
    echo "ERRO interno: git add -A no sandbox falhou" >&2
    exit 2
fi
if ! sbgit diff --cached --name-only > "$SANDBOX/.git/72-idx.lst"; then
    echo "ERRO interno: git diff --cached (índice do sandbox) falhou" >&2
    exit 2
fi
if ! mapfile -t IDX < "$SANDBOX/.git/72-idx.lst"; then
    echo "ERRO interno: mapfile (idx.lst) falhou" >&2
    exit 2
fi
# Here-string em vez de pipe (printf | grep -q): com pipefail, um SIGPIPE
# do produtor viraria falso negativo. O texto é montado uma vez e a
# comparação passa pelo grep_contem, que separa rc 1 de rc > 1.
IDX_TXT=$(printf '%s\n' "${IDX[@]}")
for nome in "${SENSIVEIS[@]}"; do
    if grep_contem "$nome" "$IDX_TXT"; then
        report "[D] $nome" "seria indexado por git add -A"
    fi
done
for nome in "${VERSIONAVEIS[@]}"; do
    if ! grep_contem "$nome" "$IDX_TXT"; then
        report "[D] $nome" "não seria indexado por git add -A"
    fi
done

# --- Regra C: nenhum sensível rastreado no índice real ----------------------
if ! git -C "$RAIZ" ls-files -z -- ':(glob)**/.env' \
        ':(glob)**/.env.bak*' ':(glob)**/.env.*.bak*' ':(glob)**/.gh_deploy_key*' \
        > "$SANDBOX/.git/72-rast.lst"; then
    echo "ERRO interno: git ls-files (sensíveis rastreados) falhou" >&2
    exit 2
fi
if ! mapfile -d '' -t RAST < "$SANDBOX/.git/72-rast.lst"; then
    echo "ERRO interno: mapfile (rast.lst) falhou" >&2
    exit 2
fi
for item in "${RAST[@]}"; do
    report "[C] $(printf '%q' "$item")" "rastreado no índice (git add -f?)"
done

if [ "$VIOL" -eq 1 ]; then
    exit 1
fi
echo "OK (Issue #72): 8 nomes sensíveis ignorados e fora do git add -A, ${#VERSIONAVEIS[@]} caminhos versionáveis visíveis, nenhum sensível rastreado"
