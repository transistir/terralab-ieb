"""Regras 5 a 10, geração do INDEX e linha de comando."""
import io
from contextlib import redirect_stdout

from ferramentas.tests.apoio import CK, SKILL, SKILL_PATH, BaseTeste, decisao
from ferramentas.verificar_conhecimento import gerar_indice, main

GLOS = f'{CK}/glossario/metas.md'
STUB = '.claude/skills/gestao-indicadores/SKILL.md'


def glossario(extra):
    return f'# Glossário\n\n### G-META — Meta\n\n{extra}\n'


class Regra5Links(BaseTeste):
    def test_link_para_arquivo_inexistente(self):
        self.escrever(GLOS, glossario('[x](nao-existe.md)'))
        self.assertErro('inexistente', GLOS)

    def test_link_para_arquivo_nao_rastreado(self):
        self.escrever('docs/rascunho.txt', 'x', rastrear=False)
        self.escrever(GLOS, glossario('[x](../../rascunho.txt)'))
        self.assertErro('não rastreado', GLOS)

    def test_ancora_com_acento_e_parenteses(self):
        self.escrever(f'{CK}/CONVENCOES.md', '# Convenções\n\n## Decisão (vigente) e mais\n')
        self.escrever(GLOS, glossario('[x](../CONVENCOES.md#decisão-vigente-e-mais)'))
        self.assertSemErros()

    def test_ancora_invalida(self):
        self.escrever(GLOS, glossario('[x](../CONVENCOES.md#nao-existe) e [y](#tambem-nao)'))
        self.assertErro('âncora', GLOS)
        self.assertEqual(2, len([e for e in self.erros() if 'âncora' in e.mensagem]))

    def test_cerca_com_til_ignorada(self):
        self.escrever(GLOS, glossario('~~~\nDEC-99 [x](nada.md)\n~~~'))
        self.assertSemErros()

    def test_cerca_aninhada_so_fecha_com_o_mesmo_tamanho(self):
        self.escrever(GLOS, glossario('````markdown\n```\nDEC-99\n```\n[x](nada.md)\n````'))
        self.assertSemErros()

    def test_percent_encoding_e_titulo_com_link(self):
        self.escrever(f'{CK}/CONVENCOES.md', '# Convenções\n\n## Decisão\n\n## Ver [o índice](INDEX.md)\n')
        self.escrever(GLOS, glossario('[x](../CONVENCOES.md#decis%C3%A3o) [y](../CONVENCOES.md#ver-o-índice)'))
        self.assertSemErros()

    def test_link_para_a_raiz_do_repositorio(self):
        self.escrever(GLOS, glossario('[raiz](../../../)'))
        self.assertSemErros()

    def test_links_externos_e_ancora_local_valida(self):
        self.escrever(GLOS, glossario('[a](https://exemplo.org) [b](mailto:x@y.z) [c](#g-meta--meta)'))
        self.assertSemErros()

    def test_rev_nov26_tem_links_verificados_mas_nao_citacoes(self):
        self.escrever('docs/rev_nov26/fase2.md', '# Fase 2\n\nDEC-99 [x](nada.md)\n')
        erros = [e for e in self.erros() if e.arquivo == 'docs/rev_nov26/fase2.md']
        self.assertEqual(1, len(erros))
        self.assertIn('inexistente', erros[0].mensagem)


class Regra6Tamanho(BaseTeste):
    def test_arquivo_maior_que_24kb(self):
        self.escrever(GLOS, glossario('x' * 25000))
        self.assertErro('KB', GLOS)

    def test_arquivo_com_mais_de_400_linhas(self):
        self.escrever(GLOS, glossario('linha\n' * 401))
        self.assertErro('linhas', GLOS)

    def test_skill_com_mais_de_160_linhas(self):
        self.escrever(SKILL_PATH, SKILL + 'linha\n' * 160)
        self.assertErro('160', SKILL_PATH)

    def test_levantamento_isento_de_tamanho(self):
        self.escrever(f'{CK}/levantamento/bloco-a.md', '# Bloco A\n\n' + 'linha\n' * 451)
        self.assertSemErros()

    def test_referencia_isenta_de_tamanho(self):
        self.escrever('docs/referencia/grande.md', '# Grande\n\n' + 'x' * 30000 + '\n')
        self.atualizar_indice()
        self.assertSemErros()


class Regra7Indice(BaseTeste):
    def test_arquivo_fora_do_indice(self):
        self.escrever(f'{CK}/glossario/novo.md', '# Novo\n')
        self.assertErro('INDEX', f'{CK}/glossario/novo.md')

    def test_alcancavel_por_link_a_partir_do_indice(self):
        self.escrever(f'{CK}/glossario/novo.md', '# Novo\n')
        self.escrever(GLOS, glossario('[novo](novo.md)'))
        self.assertSemErros()


class Regra8Termos(BaseTeste):
    def test_termo_de_fornecedor_na_skill(self):
        for termo in ('use ask_user', 'abra o LSP', 'veja a Call Hierarchy'):
            self.escrever(SKILL_PATH, SKILL + termo + '\n')
            self.assertErro('fornecedor', SKILL_PATH)

    def test_termo_fora_da_skill_nao_conta(self):
        self.escrever(GLOS, glossario('o ask_user'))
        self.assertSemErros()


class Regra9Rastreio(BaseTeste):
    def test_md_no_escopo_sem_rastreio(self):
        self.escrever(f'{CK}/levantamento/solto.md', '# Solto\n', rastrear=False)
        self.atualizar_indice()
        self.assertErro('rastreado', f'{CK}/levantamento/solto.md')

    def test_arquivo_appledouble_ignorado(self):
        (self.raiz / f'{CK}/._INDEX.md').write_bytes(b'\x00\x05\x16\x07\xff\xfe')
        self.assertSemErros()

    def test_md_fora_do_escopo_nao_conta(self):
        self.escrever('docs/smoke/x.md', '# X\n', rastrear=False)
        self.assertSemErros()


class Regra10Stub(BaseTeste):
    def test_stub_com_frontmatter_divergente(self):
        self.escrever(STUB, '---\nname: gestao-indicadores\ndescription: Outra.\n---\n\nVer .github/skills.\n')
        self.assertErro('frontmatter', STUB)

    def test_symlink_para_a_skill_do_projeto(self):
        (self.raiz / '.claude/skills').mkdir(parents=True)
        (self.raiz / '.claude/skills/gestao-indicadores').symlink_to('../../.github/skills/gestao-indicadores')
        self.assertSemErros()

    def test_symlink_com_a_skill_apagada(self):
        (self.raiz / '.claude/skills').mkdir(parents=True)
        (self.raiz / '.claude/skills/gestao-indicadores').symlink_to('../../.github/skills/gestao-indicadores')
        self.apagar(SKILL_PATH)
        self.assertErro('SKILL.md', '.claude/skills/gestao-indicadores')

    def test_symlink_quebrado_ou_para_outro_destino(self):
        (self.raiz / '.claude/skills').mkdir(parents=True)
        link = self.raiz / '.claude/skills/gestao-indicadores'
        link.symlink_to('../../nao-existe')
        self.assertErro('symlink', '.claude/skills/gestao-indicadores')
        link.unlink()
        (self.raiz / 'outra').mkdir()
        link.symlink_to('../../outra')
        self.assertErro('symlink', '.claude/skills/gestao-indicadores')

    def test_stub_igual(self):
        self.escrever(STUB, '---\nname: gestao-indicadores\ndescription: Guia de indicadores.\n---\n\nx\n')
        self.assertSemErros()


class Indice(BaseTeste):
    def test_indice_agrupa_decisoes_por_status(self):
        self.escrever(f'{CK}/decisoes/DEC-25-eventos.md',
                      decisao('DEC-25', 'eventos', campos={'Status': 'a confirmar'}))
        texto = gerar_indice(self.raiz)
        self.assertIn('### Aprovadas', texto)
        self.assertIn('### A confirmar', texto)
        self.assertIn('- [DEC-15](decisoes/DEC-15-regra.md) — Título regra — sistema', texto)
        self.assertLess(texto.index('DEC-15]'), texto.index('DEC-16]'))
        self.assertLess(texto.index('### Aprovadas'), texto.index('### A confirmar'))

    def test_ordem_natural_dos_ids(self):
        for id_ in ('D9', 'D10', 'D1a', 'DEC-2'):
            self.escrever(f'{CK}/decisoes/{id_}-x.md', decisao(id_))
        texto = gerar_indice(self.raiz)
        ordem = [texto.index(f'[{i}]') for i in ('D1a', 'D9', 'D10', 'DEC-2', 'DEC-15')]
        self.assertEqual(sorted(ordem), ordem)

    def test_indice_codifica_nomes_com_espaco_e_simbolos(self):
        for nome in ('indicadores atuais.md', 'a#b.md', '100%.md'):
            self.escrever(f'{CK}/mapa/{nome}', '# Ficha\n')
        self.atualizar_indice()
        self.assertSemErros()

    def test_indice_lista_os_ids_definidos_em_cada_arquivo(self):
        texto = gerar_indice(self.raiz)
        self.assertIn('(glossario/metas.md) — Glossário — metas — IDs: G-META', texto)
        self.assertIn('— IDs: PC-01', texto)

    def test_indice_e_estavel(self):
        self.assertEqual((self.raiz / f'{CK}/INDEX.md').read_text(encoding='utf-8'), gerar_indice(self.raiz))


class LinhaDeComando(BaseTeste):
    def test_main_retorna_1_com_erro_e_0_sem(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(0, main([], raiz=self.raiz, rastreados=set(self.arquivos)))
            self.escrever(GLOS, glossario('DEC-99'))
            saida = io.StringIO()
            with redirect_stdout(saida):
                self.assertEqual(1, main([], raiz=self.raiz, rastreados=set(self.arquivos)))
        self.assertIn(f'{GLOS}:', saida.getvalue())

    def test_main_indice_grava_o_arquivo(self):
        self.escrever(f'{CK}/glossario/novo.md', '# Novo termo\n')
        with redirect_stdout(io.StringIO()):
            self.assertEqual(0, main(['--indice'], raiz=self.raiz, rastreados=set(self.arquivos)))
        self.assertIn('glossario/novo.md', (self.raiz / f'{CK}/INDEX.md').read_text(encoding='utf-8'))
