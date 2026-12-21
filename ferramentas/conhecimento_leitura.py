"""Leitura da base de conhecimento: constantes, Erro, parsing de Markdown e decisões."""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass

CK = 'docs/conhecimento'
INDEX = f'{CK}/INDEX.md'
SKILL_ORIGEM = '.github/skills/gestao-indicadores/SKILL.md'
STUB = '.claude/skills/gestao-indicadores/SKILL.md'
SO_LINKS = (f'{CK}/levantamento/', 'docs/rev_nov26/', 'docs/referencia/')
SEM_TAMANHO = SO_LINKS
MAX_BYTES, MAX_LINHAS, MAX_SKILL = 24 * 1024, 400, 160

TIPOS = {'domínio', 'técnica', 'processo'}
STATUS = {'aprovada': 'Aprovadas', 'a confirmar': 'A confirmar', 'adiada': 'Adiadas', 'substituída': 'Substituídas'}
ALCANCES = {'sistema', 'proposta institucional', 'sistema + proposta institucional', 'processo'}
OBRIGATORIOS = ('ID', 'Tipo', 'Status', 'Origem', 'Alcance')
VAZIO = {'', '—', '-'}

RE_NOME = re.compile(r'^(D\d+[a-z]?|DEC-\d+)-[a-z0-9-]+\.md$')
RE_CITA = {
    'DEC': re.compile(r'(?<![\w-])(DEC-\d+)(?!\w)'),
    'PC': re.compile(r'(?<![\w-])(PC-\d+)(?!\w)'),
    'G': re.compile(r'(?<![\w-])(G-[A-Z0-9]+(?:-[A-Z0-9]+)*)(?!\w)'),
}
RE_DEF_G = re.compile(r'^###\s+(G-[A-Z0-9]+(?:-[A-Z0-9]+)*)(?!\w)')
RE_DEF_PC = re.compile(r'^##\s+(PC-\d+)(?!\w)')
RE_LINK = re.compile(r'!?\[([^\]]*)\]\(([^)\s]+)(?:\s+"[^"]*")?\)')
RE_TITULO = re.compile(r'^(#{1,6})\s+(.*?)\s*#*\s*$')
RE_CAMPO = re.compile(r'^-\s+([^:]+):\s*(.*)$')
FORNECEDOR = [re.compile(r'ask_user', re.I), re.compile(r'\bLSP\b'), re.compile(r'call hierarchy', re.I)]
SECOES = [('glossario', 'Glossário'), ('mapa', 'Mapa conceito → código'), ('perguntas', 'Perguntas de competência')]


@dataclass(frozen=True)
class Erro:
    arquivo: str
    linha: int
    mensagem: str

    def __str__(self):
        return f'{self.arquivo}:{self.linha}: {self.mensagem}'


# ---------- leitura ----------

def _linhas_sem_codigo(texto):
    """Linhas do texto com os blocos de código esvaziados (mantém a numeração)."""
    saida, cerca = [], None  # (caractere, tamanho) da cerca aberta
    for linha in texto.split('\n'):
        m = re.match(r'^\s*(`{3,}|~{3,})(.*)$', linha)
        if m and cerca is None:
            cerca = (m.group(1)[0], len(m.group(1)))
            saida.append('')
        elif m and m.group(1)[0] == cerca[0] and len(m.group(1)) >= cerca[1] and not m.group(2).strip():
            cerca = None
            saida.append('')
        else:
            saida.append('' if cerca else linha)
    return saida


def _slug(titulo):
    titulo = RE_LINK.sub(lambda m: m.group(1), titulo)
    titulo = re.sub(r'[^\w\- ]', '', titulo.strip().lower())
    return titulo.replace(' ', '-')


def _ancoras(texto):
    vistas, ancoras = {}, set()
    for linha in _linhas_sem_codigo(texto):
        m = RE_TITULO.match(linha)
        if m:
            base = _slug(m.group(2))
            n = vistas.get(base, 0)
            vistas[base] = n + 1
            ancoras.add(base if n == 0 else f'{base}-{n}')
    return ancoras


def _titulo(texto):
    for linha in texto.split('\n'):
        if linha.startswith('# '):
            return linha[2:].strip()
    return ''


def _frontmatter(texto):
    partes = texto.split('---', 2)
    if not texto.startswith('---') or len(partes) < 3:
        return {}
    pares = (l.split(':', 1) for l in partes[1].strip().split('\n') if ':' in l)
    return {k.strip(): v.strip() for k, v in pares}


def _rel(raiz, p):
    return p.relative_to(raiz).as_posix()


def _rastreados_git(raiz):
    saida = subprocess.run(['git', 'ls-files', '-z'], cwd=raiz, capture_output=True, check=True)
    return {p for p in saida.stdout.decode('utf-8').split('\0') if p}


def _escopo(raiz):
    """(arquivo, completo) para cada .md em disco dentro do escopo."""
    vistos = []
    for p in sorted((raiz / CK).rglob('*.md')) if (raiz / CK).is_dir() else []:
        rel = _rel(raiz, p)
        if p.name.startswith('._'):
            continue
        vistos.append((rel, not rel.startswith(SO_LINKS)))
    for pasta in ('docs/rev_nov26', 'docs/referencia'):
        vistos += [(_rel(raiz, p), False) for p in sorted((raiz / pasta).glob('*.md')) if not p.name.startswith('._')]
    skills = raiz / '.github/skills'
    vistos += [(_rel(raiz, p), True) for p in sorted(skills.rglob('SKILL.md'))] if skills.is_dir() else []
    return vistos


# ---------- decisões ----------

def _ler_decisao(rel, texto):
    campos, linhas_campo, secoes = {}, {}, set()
    for n, linha in enumerate(texto.split('\n'), 1):
        if linha.startswith('## '):
            secoes.add(linha[3:].strip())
        elif not secoes:
            m = RE_CAMPO.match(linha)
            if m:
                campos[m.group(1).strip()] = m.group(2).strip()
                linhas_campo[m.group(1).strip()] = n
    nome = rel.rsplit('/', 1)[-1]
    m = RE_NOME.match(nome)
    return {'arquivo': rel, 'nome': nome, 'prefixo': m.group(1) if m else None,
            'campos': campos, 'linhas': linhas_campo, 'secoes': secoes,
            'id': campos.get('ID') or (m.group(1) if m else None), 'titulo': _titulo(texto)}


def _lista_ids(valor):
    return [] if valor.strip() in VAZIO else [v.strip() for v in valor.split(',') if v.strip()]


def _chave_id(id_):
    m = re.match(r'^(DEC-|D)(\d+)([a-z]?)$', id_ or '')
    return (1 if m.group(1) == 'DEC-' else 0, int(m.group(2)), m.group(3)) if m else (2, 0, id_ or '')
