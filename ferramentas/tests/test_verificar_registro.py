"""Regras 1 a 4: nomes, IDs únicos, cabeçalho das decisões e citações."""
from ferramentas.tests.apoio import CK, BaseTeste, decisao

D15 = f'{CK}/decisoes/DEC-15-regra.md'
D16 = f'{CK}/decisoes/DEC-16-outra.md'
GLOS = f'{CK}/glossario/metas.md'


class Regra1Nomes(BaseTeste):
    def test_base_valida_nao_tem_erros(self):
        self.assertSemErros()

    def test_nome_de_arquivo_fora_do_padrao(self):
        self.escrever(f'{CK}/decisoes/dec15.md', decisao('DEC-17'))
        self.atualizar_indice()
        self.assertErro('nome', f'{CK}/decisoes/dec15.md')

    def test_id_diferente_do_prefixo(self):
        self.escrever(f'{CK}/decisoes/DEC-17-x.md', decisao('DEC-18'))
        self.atualizar_indice()
        self.assertErro('prefixo', f'{CK}/decisoes/DEC-17-x.md')

    def test_decisao_legada_com_letra(self):
        self.escrever(f'{CK}/decisoes/D1a-pessoas.md', decisao('D1a'))
        self.atualizar_indice()
        self.assertSemErros()


class Regra2Unicos(BaseTeste):
    def test_decisao_duplicada(self):
        self.escrever(f'{CK}/decisoes/DEC-15-copia.md', decisao())
        self.atualizar_indice()
        self.assertErro('duplicado')

    def test_duplicadas_sao_todas_verificadas(self):
        self.escrever(f'{CK}/decisoes/DEC-15-copia.md', decisao(campos={'Tipo': 'xx'}))
        self.escrever(D15, decisao(campos={'Status': 'yy'}))
        self.atualizar_indice()
        self.assertErro('Tipo inválido', f'{CK}/decisoes/DEC-15-copia.md')
        self.assertErro('Status inválido', D15)

    def test_termo_duplicado(self):
        self.escrever(f'{CK}/glossario/outro.md', '# Outro\n\n### G-META — Meta de novo\n')
        self.atualizar_indice()
        self.assertErro('G-META duplicado')

    def test_pergunta_duplicada(self):
        self.escrever(f'{CK}/perguntas/mais.md', '# Mais\n\n## PC-01 — Repetida\n')
        self.atualizar_indice()
        self.assertErro('PC-01 duplicado')


class Regra3Cabecalho(BaseTeste):
    def test_campo_obrigatorio_faltando(self):
        self.escrever(D15, decisao(remover=('Origem',)))
        self.assertErro('Origem', D15)

    def test_status_invalido(self):
        self.escrever(D15, decisao(campos={'Status': 'vigente'}))
        self.assertErro('Status', D15)

    def test_tipo_invalido(self):
        self.escrever(D15, decisao(campos={'Tipo': 'negócio'}))
        self.assertErro('Tipo', D15)

    def test_alcance_invalido(self):
        self.escrever(D15, decisao(campos={'Alcance': 'global'}))
        self.assertErro('Alcance', D15)

    def test_alcance_processo_exige_tipo_processo(self):
        self.escrever(D15, decisao(campos={'Alcance': 'processo'}))
        self.assertErro('processo', D15)
        self.escrever(D15, decisao(campos={'Alcance': 'processo', 'Tipo': 'processo'}))
        self.assertSemErros()

    def test_data_invalida(self):
        self.escrever(D15, decisao(campos={'Data': '13/11/2026'}))
        self.assertErro('Data', D15)

    def test_aprovada_sem_aprovador(self):
        self.escrever(D15, decisao(remover=('Aprovada por',)))
        self.assertErro('Aprovada por', D15)

    def test_aprovador_ou_data_com_travessao_contam_como_ausentes(self):
        self.escrever(D15, decisao(campos={'Aprovada por': '—'}))
        self.assertErro('exige o campo Aprovada por', D15)
        self.escrever(D15, decisao(campos={'Data': '—', 'Origem': '-'}))
        self.assertErro('exige o campo Data', D15)
        self.assertErro('campo obrigatório ausente: Origem', D15)

    def test_a_confirmar_dispensa_data_e_aprovador(self):
        self.escrever(D15, decisao(campos={'Status': 'a confirmar'}, remover=('Data', 'Aprovada por')))
        self.assertSemErros()

    def test_substituida_sem_alvo(self):
        self.escrever(D15, decisao(campos={'Status': 'substituída'}))
        self.assertErro('Substituída por', D15)

    def test_substituicao_sem_reciprocidade(self):
        self.escrever(D16, decisao('DEC-16', 'outra', campos={'Substitui': 'DEC-15'}))
        self.assertErro('reciprocidade', D16)

    def test_substituicao_reciproca_com_dois_alvos(self):
        self.escrever(f'{CK}/decisoes/D9-local.md',
                      decisao('D9', campos={'Status': 'substituída', 'Substituída por': 'DEC-16'}))
        self.escrever(D15, decisao(campos={'Status': 'substituída', 'Substituída por': 'DEC-16'}))
        self.escrever(D16, decisao('DEC-16', 'outra', campos={'Substitui': 'DEC-15, D9'}))
        self.atualizar_indice()
        self.assertSemErros()

    def test_substitui_id_inexistente(self):
        self.escrever(D16, decisao('DEC-16', 'outra', campos={'Substitui': 'DEC-40'}))
        self.assertErro('Substitui cita decisão inexistente: DEC-40', D16)

    def test_secao_historico_obrigatoria(self):
        self.escrever(D15, decisao(secoes=('Decisão',)))
        self.assertErro('Histórico', D15)

    def test_campo_publico_opcional(self):
        self.escrever(D15, decisao(campos={'Público': 'IEB e parceiras'}))
        self.assertSemErros()


class Regra4Citacoes(BaseTeste):
    def test_id_solto_inexistente(self):
        self.escrever(GLOS, '# Glossário\n\n### G-META — Meta\n\nVer DEC-99 e PC-07.\n')
        self.assertErro('DEC-99', GLOS)
        self.assertErro('PC-07', GLOS)

    def test_levantamento_isento_de_citacoes(self):
        self.assertSemErros()  # bloco-a.md cita DEC-99

    def test_id_em_bloco_de_codigo_ignorado(self):
        self.escrever(GLOS, '# Glossário\n\n### G-META — Meta\n\n```\nDEC-99 G-NADA\n```\n')
        self.assertSemErros()

    def test_limite_de_palavra_em_termo(self):
        self.escrever(GLOS, '# Glossário\n\n### G-META — Meta\n\nVer G-META, F-G6 e BLOG-X.\n')
        self.assertSemErros()
        self.escrever(GLOS, '# Glossário\n\n### G-META — Meta\n\nVer G-METAS.\n')
        self.assertErro('G-METAS', GLOS)

    def test_link_para_decisao_sem_id_no_texto(self):
        self.escrever(GLOS, '# Glossário\n\n### G-META — Meta\n\nVer [a regra](../decisoes/DEC-15-regra.md).\n')
        self.assertErro('DEC-15', GLOS)
        self.escrever(GLOS, '# Glossário\n\n### G-META — Meta\n\nVer [DEC-15](../decisoes/DEC-15-regra.md).\n')
        self.assertSemErros()

    def test_id_do_link_comparado_com_limite_de_palavra(self):
        self.escrever(f'{CK}/decisoes/D1-pessoas.md', decisao('D1'))
        self.escrever(f'{CK}/decisoes/D10-outra.md', decisao('D10'))
        self.atualizar_indice()
        self.escrever(GLOS, '# Glossário\n\n### G-META — Meta\n\n[D10](../decisoes/D1-pessoas.md)\n')
        self.assertErro('sem o ID D1 no texto', GLOS)

    def test_skill_tambem_tem_citacoes_verificadas(self):
        self.escrever('.github/skills/gestao-indicadores/SKILL.md',
                      '---\nname: gestao-indicadores\ndescription: Guia de indicadores.\n---\n\nVer DEC-77.\n')
        self.assertErro('DEC-77')
