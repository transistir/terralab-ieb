"""A imagem Docker não pode conter segredos nem metadados de VCS (Issue #76).

O Dockerfile copia a raiz do contexto com `COPY . .` (Dockerfile:23); sem
.dockerignore, o `.git`, o `.env` e a chave de deploy do checkout entram na
imagem. A família sensível (F) é a mesma da checagem de contexto
(scripts/check_dockerignore.sh, regra A): `.git`, `.env*`, `.gh_deploy_key*`,
`*.bak*`, `*.dump*`, `db.sqlite3`, `.claude` e `.hermes`.

Dois níveis:
- Teste 1 (roda sempre): a varredura `achados` encontra todas as famílias de
  F aninhadas em TemporaryDirectory — não pode regredir para "só a raiz".
- Teste 2 (só dentro do container, parents[3] == /app): o filesystem do
  CONTAINER RODANDO está limpo — não é inspeção da imagem por ID; essa
  evidência é a T5.5 no servidor (plano #76). /app/media e /app/staticfiles
  ficam de fora da varredura porque são volumes com dados de usuário
  (docker-compose.yml:9-11).
"""
import os
from fnmatch import fnmatch
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import skipUnless

from django.test import SimpleTestCase

# Mesmas famílias da regra A de scripts/check_dockerignore.sh (Issue #76).
FAMILIAS = (
    ".git",
    ".env*",
    ".gh_deploy_key*",
    "*.bak*",
    "*.dump*",
    "db.sqlite3",
    ".claude",
    ".hermes",
)

APP = Path(__file__).resolve().parents[3]


def achados(raiz, ignorar=()):
    """Caminhos sob `raiz` cujo basename casa com F, em qualquer profundidade.

    Varre com os.walk sem seguir symlinks e compara o basename de cada
    arquivo ou diretório com cada padrão de F. `ignorar` recebe caminhos de
    diretórios a podar da varredura (volumes montados sobre a imagem).
    """
    podados = {os.path.abspath(str(p)) for p in ignorar}
    resultado = []
    for dirpath, dirnames, filenames in os.walk(raiz, followlinks=False):
        dirpath = Path(dirpath)
        dirnames[:] = sorted(
            d for d in dirnames
            if os.path.abspath(str(dirpath / d)) not in podados
        )
        for nome in dirnames + filenames:
            if any(fnmatch(nome, padrao) for padrao in FAMILIAS):
                resultado.append(str(dirpath / nome))
    return sorted(resultado)


class VarreduraFamiliasTest(SimpleTestCase):
    def test_canarios_aninhados_sao_achados(self):
        # Diretórios com nome sensível são achados por si só (o plano manda
        # comparar o basename de arquivo OU diretório); o payload dentro
        # deles prova que a varredura desce sem fingir que o filho é o achado.
        diretorios = (
            ".git",
            "sub/profundo/.git",
            ".claude",
            "sub/.claude",
            ".hermes",
            "sub/profundo/.hermes",
        )
        payload = {".git": "HEAD", ".claude": "settings.local.json", ".hermes": "x"}
        arquivos = (
            ".env",
            "sub/.env.local",
            ".env.bak-issue55",
            "sub/.env.prod.bak-20261118",
            ".gh_deploy_key",
            "sub/.gh_deploy_key.pub",
            "x.bak",
            "sub/settings.py.bak-1",
            "terralab.dump",
            "sub/.terralab.dump.tmp.AbC123",
            "db.sqlite3",
            "sub/db.sqlite3",
            "mantido.txt",
        )
        with TemporaryDirectory() as tmp:
            raiz = Path(tmp)
            for rel in diretorios:
                (raiz / rel / payload[Path(rel).name]).parent.mkdir(
                    parents=True, exist_ok=True
                )
                (raiz / rel / payload[Path(rel).name]).write_text("", encoding="utf-8")
            for rel in arquivos:
                (raiz / rel).parent.mkdir(parents=True, exist_ok=True)
                (raiz / rel).write_text("", encoding="utf-8")
            resultado = achados(raiz)
        esperados = sorted(
            str(raiz / c) for c in diretorios + arquivos if c != "mantido.txt"
        )
        self.assertEqual(
            resultado, esperados, "varredura deveria achar exatamente os canários de F"
        )


class ImagemLimpaTest(SimpleTestCase):
    """T2: o filesystem do container rodando não tem famílias de F.

    Varre a árvore /app do container em execução (parents[3] == /app), com
    os volumes media/staticfiles podados — NÃO a imagem por ID, que é a
    evidência da T5.5 no servidor (plano #76).
    """

    @skipUnless(APP == Path("/app"), "só roda dentro do container (parents[3] == /app)")
    def test_imagem_real_sem_familias_sensiveis(self):
        # Controle positivo: a varredura enxerga a árvore útil do container.
        for existente in (
            "docker/uwsgi.ini",
            "docker/scripts/dump_producao.sh",
            "scripts/check_tls_expiry.py",
        ):
            self.assertTrue((APP / existente).exists(), f"esperado no container: {existente}")
        self.assertEqual(
            achados(APP, ignorar={APP / "media", APP / "staticfiles"}),
            [],
            "o container não pode conter .git, .env, chave de deploy nem outros segredos",
        )
