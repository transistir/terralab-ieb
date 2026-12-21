"""Geração do docs/conhecimento/INDEX.md."""
from __future__ import annotations

from pathlib import Path
from urllib.parse import quote

from ferramentas.conhecimento_leitura import (
    CK, RE_DEF_G, RE_DEF_PC, SECOES, STATUS, _chave_id, _ler_decisao, _linhas_sem_codigo, _titulo,
)


def _ids_definidos(texto):
    """IDs G-* e PC-* definidos em títulos, para o INDEX dizer onde achar cada um."""
    ids = [m.group(1) for linha in _linhas_sem_codigo(texto) for r in (RE_DEF_G, RE_DEF_PC) if (m := r.match(linha))]
    return f' — IDs: {", ".join(ids)}' if ids else ''


def gerar_indice(raiz):
    """Texto do INDEX.md a partir dos arquivos em disco."""
    raiz, ck = Path(raiz), Path(raiz) / CK
    ler = lambda p: p.read_text(encoding='utf-8')  # noqa: E731
    saida = ['# Índice da base de conhecimento', '',
             'Gerado por `python3 ferramentas/verificar_conhecimento.py --indice`. Não edite à mão.', '',
             'Comece por [CONVENCOES.md](CONVENCOES.md). Numa tarefa, carregue a skill, '
             'este índice e só os arquivos dos IDs da tarefa.', '']

    def secao(titulo, linhas):
        if linhas:
            saida.extend([f'## {titulo}', '', *linhas, ''])

    def lista(pasta, prefixo):
        arquivos = sorted(p for p in pasta.rglob('*.md') if not p.name.startswith('._')) if pasta.is_dir() else []
        return [f'- [{p.name}]({quote(prefixo + p.relative_to(pasta).as_posix())}) — {_titulo(ler(p))}'
                f'{_ids_definidos(ler(p))}' for p in arquivos]

    secao('Geral', [f'- [{p.name}]({quote(p.name)}) — {_titulo(ler(p))}'
                    for p in sorted(ck.glob('*.md')) if p.name != 'INDEX.md' and not p.name.startswith('._')])
    pasta_dec = ck / 'decisoes'
    decs = [_ler_decisao(f'{CK}/decisoes/{p.name}', ler(p)) for p in sorted(pasta_dec.glob('*.md'))
            if not p.name.startswith('._')] \
        if pasta_dec.is_dir() else []
    if decs:
        saida.extend(['## Decisões', ''])
        grupos = list(STATUS.items()) + [(None, 'Outras')]
        for status, rotulo in grupos:
            do_grupo = [d for d in decs if d['campos'].get('Status') == status
                        or (status is None and d['campos'].get('Status') not in STATUS)]
            if not do_grupo:
                continue
            saida.extend([f'### {rotulo}', ''])
            for d in sorted(do_grupo, key=lambda x: _chave_id(x['id'])):
                titulo = d['titulo'].split(' — ', 1)[-1]
                saida.append(f'- [{d["id"]}](decisoes/{quote(d["nome"])}) — {titulo} — {d["campos"].get("Alcance", "")}')
            saida.append('')
    conhecidas = {nome for nome, _ in SECOES} | {'decisoes', 'levantamento'}
    outras = sorted(p.name for p in ck.iterdir() if p.is_dir() and p.name not in conhecidas) if ck.is_dir() else []
    for nome, titulo in SECOES + [(n, n) for n in outras]:
        secao(titulo, lista(ck / nome, f'{nome}/'))
    secao('Levantamento (registro de origem, não normativo)', lista(ck / 'levantamento', 'levantamento/'))
    secao('Referência (histórica, não normativa)', lista(raiz / 'docs/referencia', '../referencia/'))
    while saida and saida[-1] == '':
        saida.pop()
    return '\n'.join(saida) + '\n'
