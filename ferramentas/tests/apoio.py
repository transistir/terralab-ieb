"""Base mínima válida e utilitários para os testes do verificador."""
import tempfile
import unittest
from pathlib import Path

from ferramentas.verificar_conhecimento import gerar_indice, verificar

CK = 'docs/conhecimento'
SKILL_PATH = '.github/skills/gestao-indicadores/SKILL.md'
SKILL = (
    '---\nname: gestao-indicadores\ndescription: Guia de indicadores.\n---\n\n'
    '# Skill de indicadores\n\nComece pelo INDEX. Exemplo: DEC-15.\n'
)


def decisao(id_='DEC-15', slug='regra', campos=None, remover=(), secoes=('Decisão', 'Histórico')):
    """Arquivo de decisão válido, com campos ajustáveis."""
    c = {
        'ID': id_, 'Tipo': 'domínio', 'Status': 'aprovada', 'Data': '2026-11-13',
        'Aprovada por': 'Gestor', 'Origem': 'levantamento', 'Alcance': 'sistema',
        'Substitui': '—', 'Substituída por': '—',
    }
    c.update(campos or {})
    for k in remover:
        c.pop(k)
    linhas = [f'# {id_} — Título {slug}', ''] + [f'- {k}: {v}' for k, v in c.items()]
    for s in secoes:
        linhas += ['', f'## {s}', 'Texto.']
    return '\n'.join(linhas) + '\n'


class BaseTeste(unittest.TestCase):
    """Cria em disco uma base válida; cada teste altera o que precisa."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.raiz = Path(self._tmp.name)
        self.arquivos = set()
        self.escrever(f'{CK}/CONVENCOES.md', '# Convenções\n\nTexto.\n')
        self.escrever(f'{CK}/decisoes/DEC-15-regra.md', decisao())
        self.escrever(f'{CK}/decisoes/DEC-16-outra.md', decisao('DEC-16', 'outra'))
        self.escrever(f'{CK}/glossario/metas.md',
                      '# Glossário — metas\n\n### G-META — Meta\n\n- Decisões: DEC-15\n')
        self.escrever(f'{CK}/perguntas/perguntas-competencia.md',
                      '# Perguntas\n\n## PC-01 — Quantas pessoas?\n\nUsa G-META e DEC-16.\n')
        self.escrever(f'{CK}/levantamento/bloco-a.md', '# Bloco A\n\nCita DEC-99 solto (isento).\n')
        self.escrever(SKILL_PATH, SKILL)
        self.atualizar_indice()

    def tearDown(self):
        self._tmp.cleanup()

    def escrever(self, caminho, texto, rastrear=True):
        p = self.raiz / caminho
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(texto, encoding='utf-8')
        if rastrear:
            self.arquivos.add(caminho)

    def apagar(self, caminho):
        (self.raiz / caminho).unlink()
        self.arquivos.discard(caminho)

    def atualizar_indice(self):
        self.escrever(f'{CK}/INDEX.md', gerar_indice(self.raiz))

    def erros(self):
        return verificar(self.raiz, set(self.arquivos))

    def assertSemErros(self):
        erros = self.erros()
        self.assertEqual([], [str(e) for e in erros])

    def assertErro(self, trecho, arquivo=None):
        erros = self.erros()
        achou = [e for e in erros if trecho in e.mensagem and (arquivo is None or e.arquivo == arquivo)]
        self.assertTrue(achou, f'esperava erro com {trecho!r} em {arquivo}; obtidos: {[str(e) for e in erros]}')
