"""Verificador de coerência da base de conhecimento do Terralab-IEB.

Só biblioteca padrão (Python >= 3.10). Uso:
    python3 ferramentas/verificar_conhecimento.py            # verifica
    python3 ferramentas/verificar_conhecimento.py --indice   # gera o INDEX e verifica
Regras: ver docs/conhecimento/CONVENCOES.md e ferramentas/README.md.
"""
from __future__ import annotations

import argparse
import re
import sys
from urllib.parse import unquote
from datetime import date
from pathlib import Path

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ferramentas.conhecimento_indice import gerar_indice  # noqa: E402
from ferramentas.conhecimento_leitura import (  # noqa: E402
    ALCANCES, CK, FORNECEDOR, INDEX, MAX_BYTES, MAX_LINHAS, MAX_SKILL, OBRIGATORIOS, RE_CITA, RE_DEF_G,
    RE_DEF_PC, RE_LINK, RE_NOME, SEM_TAMANHO, SKILL_ORIGEM, STATUS, STUB, TIPOS, VAZIO, Erro, _ancoras,
    _escopo, _frontmatter, _ler_decisao, _linhas_sem_codigo, _lista_ids, _rastreados_git, _rel,
)

__all__ = ['Erro', 'gerar_indice', 'main', 'verificar']



def _verificar_decisao(d, todas, erros):
    arq, ln = d['arquivo'], d['linhas']
    c = {k: v for k, v in d['campos'].items() if v.strip() not in VAZIO}

    def erro(msg, campo=None):
        erros.append(Erro(arq, ln.get(campo, 1), msg))

    if not d['prefixo']:
        erro(f'nome fora do padrão <ID>-<slug>.md: {d["nome"]}')
    elif c.get('ID') and c['ID'] != d['prefixo']:
        erro(f'ID {c["ID"]} difere do prefixo {d["prefixo"]} do arquivo', 'ID')
    for campo in OBRIGATORIOS:
        if not c.get(campo):
            erro(f'campo obrigatório ausente: {campo}')
    tipo, status, alcance = c.get('Tipo'), c.get('Status'), c.get('Alcance')
    if tipo and tipo not in TIPOS:
        erro(f'Tipo inválido: {tipo}', 'Tipo')
    if status and status not in STATUS:
        erro(f'Status inválido: {status}', 'Status')
    if alcance and alcance not in ALCANCES:
        erro(f'Alcance inválido: {alcance}', 'Alcance')
    if alcance == 'processo' and tipo != 'processo':
        erro('Alcance processo exige Tipo processo', 'Alcance')
    if status in ('aprovada', 'substituída'):
        for campo in ('Data', 'Aprovada por'):
            if not c.get(campo):
                erro(f'{status} exige o campo {campo}')
    if c.get('Data'):
        try:
            date.fromisoformat(c['Data'])
            ok = bool(re.fullmatch(r'\d{4}-\d{2}-\d{2}', c['Data']))
        except ValueError:
            ok = False
        if not ok:
            erro(f'Data fora do formato AAAA-MM-DD: {c["Data"]}', 'Data')
    alvos = _lista_ids(c.get('Substituída por', ''))
    if status == 'substituída' and not alvos:
        erro('status substituída exige Substituída por', 'Status')
    for campo, inverso in (('Substitui', 'Substituída por'), ('Substituída por', 'Substitui')):
        for alvo in _lista_ids(c.get(campo, '')):
            outra = todas.get(alvo)
            if outra is None:
                erro(f'{campo} cita decisão inexistente: {alvo}', campo)
            elif d['id'] not in _lista_ids(outra['campos'].get(inverso, '')):
                erro(f'falta reciprocidade: {alvo} não tem {inverso}: {d["id"]}', campo)
    for secao in ('Decisão', 'Histórico'):
        if secao not in d['secoes']:
            erro(f'seção obrigatória ausente: ## {secao}')


# ---------- verificação ----------

def verificar(raiz, rastreados=None):
    """Lista de Erro para a base em `raiz`. `rastreados`: caminhos do git ls-files."""
    raiz = Path(raiz)
    rastreados = _rastreados_git(raiz) if rastreados is None else set(rastreados)
    escopo = _escopo(raiz)
    textos = {rel: (raiz / rel).read_text(encoding='utf-8') for rel, _ in escopo}
    erros = []

    decisoes, ids, lidas = {}, {}, []
    for rel in sorted(textos):
        if rel.startswith(f'{CK}/decisoes/'):
            d = _ler_decisao(rel, textos[rel])
            lidas.append(d)
            if d['id'] in decisoes:
                erros.append(Erro(rel, 1, f'{d["id"]} duplicado (também em {decisoes[d["id"]]["arquivo"]})'))
            elif d['id']:
                decisoes[d['id']] = d
    for d in lidas:
        if d['id']:
            _verificar_decisao(d, decisoes, erros)
        else:
            erros.append(Erro(d['arquivo'], 1, 'nome fora do padrão <ID>-<slug>.md e sem campo ID'))
    existentes = {'DEC': set(decisoes)}
    for tipo, regex in (('G', RE_DEF_G), ('PC', RE_DEF_PC)):
        existentes[tipo] = set()
        for rel, completo in escopo:
            if not completo:
                continue
            for n, linha in enumerate(_linhas_sem_codigo(textos[rel]), 1):
                m = regex.match(linha)
                if m and m.group(1) in ids:
                    erros.append(Erro(rel, n, f'{m.group(1)} duplicado (também em {ids[m.group(1)]})'))
                elif m:
                    ids[m.group(1)] = rel
                    existentes[tipo].add(m.group(1))

    for rel, completo in escopo:
        texto = textos[rel]
        if rel not in rastreados:
            erros.append(Erro(rel, 1, 'arquivo no escopo não rastreado pelo Git'))
        _verificar_links(raiz, rel, texto, completo, rastreados, textos, erros)
        if completo:
            _verificar_citacoes(rel, texto, existentes, erros)
        _verificar_tamanho(rel, texto, erros)
        if rel.endswith('/SKILL.md') and rel.startswith('.github/skills/'):
            for n, linha in enumerate(texto.split('\n'), 1):
                if any(r.search(linha) for r in FORNECEDOR):
                    erros.append(Erro(rel, n, 'termo de ferramenta de fornecedor na skill'))
    _verificar_indice(raiz, textos, erros)
    _verificar_stub(raiz, erros)
    return erros


def _verificar_links(raiz, rel, texto, completo, rastreados, textos, erros):
    origem = (raiz / rel).parent
    for n, linha in enumerate(_linhas_sem_codigo(texto), 1):
        for m in RE_LINK.finditer(linha):
            rotulo, alvo = m.group(1), m.group(2)
            if re.match(r'^[a-z][a-z0-9+.-]*:', alvo):
                continue
            caminho, _, ancora = alvo.partition('#')
            caminho, ancora = unquote(caminho), unquote(ancora)
            if caminho:
                destino = (origem / caminho).resolve()
                try:
                    alvo_rel = _rel(raiz.resolve(), destino)
                except ValueError:
                    erros.append(Erro(rel, n, f'link para fora do repositório: {alvo}'))
                    continue
                if not destino.exists():
                    erros.append(Erro(rel, n, f'link para arquivo inexistente: {alvo}'))
                    continue
                if destino.is_dir():
                    prefixo = '' if alvo_rel == '.' else alvo_rel.rstrip('/') + '/'
                    ok = any(p.startswith(prefixo) for p in rastreados)
                else:
                    ok = alvo_rel in rastreados
                if not ok:
                    erros.append(Erro(rel, n, f'link para arquivo não rastreado: {alvo}'))
                    continue
            else:
                alvo_rel, destino = rel, raiz / rel
            if ancora and destino.suffix == '.md':
                conteudo = textos.get(alvo_rel) or destino.read_text(encoding='utf-8')
                if ancora not in _ancoras(conteudo):
                    erros.append(Erro(rel, n, f'âncora inexistente: #{ancora} em {alvo_rel}'))
            nome = alvo_rel.rsplit('/', 1)[-1]
            mid = RE_NOME.match(nome)
            cita = mid and re.search(rf'(?<![\w-]){re.escape(mid.group(1))}(?!\w)', rotulo)
            if completo and mid and alvo_rel.startswith(f'{CK}/decisoes/') and not cita:
                erros.append(Erro(rel, n, f'link para decisão sem o ID {mid.group(1)} no texto'))


def _verificar_citacoes(rel, texto, existentes, erros):
    for n, linha in enumerate(_linhas_sem_codigo(texto), 1):
        linha = RE_LINK.sub(lambda m: m.group(1), linha)
        for tipo, regex in RE_CITA.items():
            for m in regex.finditer(linha):
                if m.group(1) not in existentes[tipo]:
                    erros.append(Erro(rel, n, f'ID citado não existe: {m.group(1)}'))


def _verificar_tamanho(rel, texto, erros):
    if rel.startswith(SEM_TAMANHO):
        return
    tamanho, linhas = len(texto.encode('utf-8')), texto.count('\n')
    if tamanho > MAX_BYTES:
        erros.append(Erro(rel, 1, f'{tamanho} bytes; limite 24 KB'))
    if linhas > MAX_LINHAS:
        erros.append(Erro(rel, 1, f'{linhas} linhas; limite {MAX_LINHAS} linhas'))
    if rel.startswith('.github/skills/') and linhas > MAX_SKILL:
        erros.append(Erro(rel, 1, f'skill com {linhas} linhas; limite {MAX_SKILL}'))


def _verificar_indice(raiz, textos, erros):
    if INDEX not in textos:
        erros.append(Erro(INDEX, 1, 'INDEX.md ausente'))
        return
    alcancados, fila = {INDEX}, [INDEX]
    while fila:
        atual = fila.pop()
        for m in RE_LINK.finditer('\n'.join(_linhas_sem_codigo(textos[atual]))):
            caminho = unquote(m.group(2).partition('#')[0])
            if not caminho or re.match(r'^[a-z][a-z0-9+.-]*:', caminho):
                continue
            try:
                alvo = _rel(raiz.resolve(), ((raiz / atual).parent / caminho).resolve())
            except ValueError:
                continue
            if alvo in textos and alvo.startswith(f'{CK}/') and alvo not in alcancados:
                alcancados.add(alvo)
                fila.append(alvo)
    for rel in sorted(textos):
        if rel.startswith(f'{CK}/') and rel not in alcancados:
            erros.append(Erro(rel, 1, 'arquivo não alcançável a partir do INDEX.md'))


def _verificar_stub(raiz, erros):
    stub, origem = raiz / STUB, raiz / SKILL_ORIGEM
    pasta, pasta_origem = stub.parent, origem.parent
    if pasta.is_symlink():
        rel = _rel(raiz, pasta)
        if not pasta.exists():
            erros.append(Erro(rel, 1, 'symlink da skill quebrado'))
        elif not origem.is_file():
            erros.append(Erro(rel, 1, f'symlink aponta para a pasta certa, mas falta {SKILL_ORIGEM}'))
        elif pasta.resolve() != pasta_origem.resolve():
            erros.append(Erro(rel, 1, f'symlink da skill aponta para outro destino: {pasta.resolve()}'))
        return
    if not stub.exists() or stub.is_symlink() or not origem.exists():
        return
    fs, fo = (_frontmatter(p.read_text(encoding='utf-8')) for p in (stub, origem))
    for chave in ('name', 'description'):
        if fs.get(chave) != fo.get(chave):
            erros.append(Erro(STUB, 1, f'frontmatter divergente da skill em {chave}'))


# ---------- linha de comando ----------

def main(argv=None, raiz=None, rastreados=None):
    parser = argparse.ArgumentParser(description='Verifica a base de conhecimento do Terralab-IEB.')
    parser.add_argument('--indice', action='store_true', help='gera docs/conhecimento/INDEX.md antes de verificar')
    args = parser.parse_args(argv)
    raiz = Path(raiz) if raiz else Path(__file__).resolve().parent.parent
    if args.indice:
        (raiz / INDEX).write_text(gerar_indice(raiz), encoding='utf-8')
        print(f'INDEX gerado: {INDEX}')
    erros = verificar(raiz, rastreados)
    for e in erros:
        print(e)
    print(f'{len(erros)} erro(s).' if erros else 'Base de conhecimento: OK.')
    return 1 if erros else 0


if __name__ == '__main__':
    sys.exit(main())
