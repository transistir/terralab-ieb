"""P0 (Fase 2, issue #60): o SQL de anonimização e as consultas de medição P1
precisam rodar sobre o esquema atual e remover todo dado pessoal.

Os .sql vivem em src/ieb/sql/ (acompanham o esquema do app) e são executados
fora do Django (psql, via docker/scripts/*.sh); aqui garantimos que continuam
válidos quando o esquema muda.
"""

import os
import re
import shutil
import stat
import subprocess
import tempfile
from datetime import date
from pathlib import Path

from django.contrib.auth import get_user_model
from django.db import connection
from django.test import TestCase

from ieb.models import (
    AIS, Aldeia, AtividadeRegistro, AtividadeRegistroFoto, AtividadeRegistroListaPresenca,
    CR, DSEI, Equipe, Escola, Indigena, Instituicao,
    OIsLocal, OIsRegional, Professores, Projeto, TIs,
)

SQL_DIR = Path(__file__).resolve().parents[1] / 'sql'
SQL_ANONIMIZAR = SQL_DIR / 'anonimizar.sql'
SQL_P1 = SQL_DIR / 'p1_estado_dados.sql'


def _executar_arquivo_sql(caminho):
    with connection.cursor() as cur:
        cur.execute(caminho.read_text(encoding='utf-8'))


class AnonimizarSqlTest(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(
            username='maria.silva', email='maria@exemplo.org',
            first_name='Maria', last_name='Silva', password='segredo123',
        )
        inst = Instituicao.objects.create(nome='IEB', sigla='IEB')
        self.equipe = Equipe.objects.create(
            nome='Maria Silva', cargo='Coordenadora', cpf='123.456.789-00',
            instituicao=inst,
        )
        self.projeto = Projeto.objects.create(nome='Projeto X', nome_fant='X')
        self.registro = AtividadeRegistro.objects.create(
            projeto=self.projeto, usuario=self.user,
            local='TI Exemplo — TI (SULAM)',
            descricao='Reunião com João e Ana na aldeia.',
            comentarios='Contato: joao@exemplo.org',
            email_organizacao='org@exemplo.org',
        )
        ti = TIs.objects.create(
            nome='TI Exemplo', area=100.0, fase='Regularizada', etnia='X',
            municipio='M', uf='AM', modalidade='Tradicional',
        )
        aldeia = Aldeia.objects.create(nome='Aldeia', tis=ti, populacao=10, ano=2020)
        self.indigena = Indigena.objects.create(
            nome='Pessoa Real', etnia='X', genero='F', cpf='111.222.333-44',
            rg='12345', data_nasc=date(1990, 5, 1), aldeia=aldeia,
        )
        self.oi_reg = OIsRegional.objects.create(
            ois_reg='OI Regional', ois_reg_sigla='OIR', endereco='Rua A, 1',
            cnpj='00.000.000/0001-00', nome_repr='Pedro', cargo='Presidente',
        )
        self.oi_loc = OIsLocal.objects.create(
            nome='OI Local', sigla='OIL', endereco='Rua B, 2',
            cnpj='11.111.111/0001-11', nome_repr='Clara', cargo_repr='Dir.',
        )
        self.cr = CR.objects.create(nome='CR Norte', coordenador='Fulano')
        # Saúde/educação: pessoas em AIS e Professores (Issue #77)
        dsei = DSEI.objects.create(nome='DSEI Exemplo', coordenador='Fulano DSEI')
        self.ais = AIS.objects.create(nome='Fulano de Tal', dsei=dsei)
        escola = Escola.objects.create(
            nome='Escola Aldeia', esfera='Municipal', aldeia=aldeia,
            coordenador='Beltrano',
        )
        self.professor = Professores.objects.create(nome='João Souza', escola=escola)
        # bulk_create não chama save(): evita gerar miniatura de arquivo inexistente.
        [self.foto] = AtividadeRegistroFoto.objects.bulk_create([AtividadeRegistroFoto(
            atividade_registro=self.registro, foto='fotos/Maria_Silva_aldeia.jpg',
            foto_thumbnail='fotos/thumbnails/Maria_Silva_aldeia.jpg',
        )])
        [self.lista] = AtividadeRegistroListaPresenca.objects.bulk_create([AtividadeRegistroListaPresenca(
            atividade_registro=self.registro, arquivo='listas_presenca/lista_Joao_Souza.pdf',
        )])

    def test_arquivo_existe(self):
        self.assertTrue(SQL_ANONIMIZAR.exists(), SQL_ANONIMIZAR)

    def test_usuarios_sem_dados_pessoais_e_sem_senha_utilizavel(self):
        _executar_arquivo_sql(SQL_ANONIMIZAR)
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, f'usuario{self.user.pk}')
        self.assertEqual(self.user.email, f'usuario{self.user.pk}@anon.local')
        self.assertEqual(self.user.first_name, '')
        self.assertEqual(self.user.last_name, '')
        self.assertFalse(self.user.has_usable_password())
        self.assertFalse(self.user.check_password('segredo123'))

    def test_usuario_com_dois_emails_allauth_anonimiza_sem_violar_unicidade(self):
        # allauth: unique (user, email) e e-mail verificado único. Dois endereços
        # do mesmo usuário não podem virar o mesmo valor (Greptile, transistir/terralab-ieb#64).
        from allauth.account.models import EmailAddress
        EmailAddress.objects.create(user=self.user, email='maria@exemplo.org', primary=True, verified=True)
        EmailAddress.objects.create(user=self.user, email='maria.pessoal@exemplo.org', primary=False, verified=True)
        _executar_arquivo_sql(SQL_ANONIMIZAR)
        emails = list(EmailAddress.objects.filter(user=self.user).values_list('email', 'primary'))
        enderecos = [e for e, _ in emails]
        self.assertEqual(len(set(enderecos)), 2, emails)
        self.assertFalse([e for e in enderecos if 'exemplo.org' in e], emails)
        self.assertIn((f'usuario{self.user.pk}@anon.local', True), emails)

    def test_equipe_sem_nome_nem_cpf(self):
        _executar_arquivo_sql(SQL_ANONIMIZAR)
        self.equipe.refresh_from_db()
        self.assertEqual(self.equipe.nome, f'Pessoa {self.equipe.pk}')
        self.assertEqual(self.equipe.cpf, '')
        self.assertEqual(self.equipe.cargo, 'Coordenadora')  # não é pessoal

    def test_registro_preserva_local_e_remove_textos_livres(self):
        _executar_arquivo_sql(SQL_ANONIMIZAR)
        self.registro.refresh_from_db()
        # `local` é necessário para o backfill de TI (B1): fica intacto.
        self.assertEqual(self.registro.local, 'TI Exemplo — TI (SULAM)')
        self.assertEqual(self.registro.email_organizacao, '')
        self.assertNotIn('João', self.registro.descricao)
        self.assertNotIn('joao@', self.registro.comentarios)
        # Estrutura preservada: projeto, autor, status
        self.assertEqual(self.registro.projeto_id, self.projeto.pk)
        self.assertEqual(self.registro.usuario_id, self.user.pk)

    def test_indigena_totalmente_anonimizado(self):
        _executar_arquivo_sql(SQL_ANONIMIZAR)
        self.indigena.refresh_from_db()
        self.assertEqual(self.indigena.nome, f'Indígena {self.indigena.pk}')
        self.assertEqual(self.indigena.cpf, '')
        self.assertEqual(self.indigena.rg, '')
        self.assertEqual(self.indigena.data_nasc, date(1900, 1, 1))
        # Etnia é dado sensível (LGPD art. 5º II); também vai.
        self.assertEqual(self.indigena.etnia, '')

    def test_representantes_e_coordenadores_removidos(self):
        _executar_arquivo_sql(SQL_ANONIMIZAR)
        self.oi_reg.refresh_from_db()
        self.oi_loc.refresh_from_db()
        self.cr.refresh_from_db()
        self.assertEqual(self.oi_reg.nome_repr, '')
        self.assertEqual(self.oi_reg.cnpj, '')
        self.assertEqual(self.oi_reg.endereco, '')
        self.assertEqual(self.oi_reg.ois_reg, 'OI Regional')  # org, não pessoa
        self.assertEqual(self.oi_loc.nome_repr, '')
        self.assertEqual(self.oi_loc.cnpj, '')
        self.assertEqual(self.cr.coordenador, '')

    def test_ais_e_professores_sem_nome_de_pessoa(self):
        # Issue #77: AIS era o único cadastro de pessoa sem anonimização.
        _executar_arquivo_sql(SQL_ANONIMIZAR)
        self.ais.refresh_from_db()
        self.professor.refresh_from_db()
        self.assertEqual(self.ais.nome, f'AIS {self.ais.pk}')
        self.assertEqual(self.professor.nome, f'Professor {self.professor.pk}')

    def test_anexos_sem_nome_de_pessoa_no_caminho(self):
        _executar_arquivo_sql(SQL_ANONIMIZAR)
        self.foto.refresh_from_db()
        self.lista.refresh_from_db()
        for caminho in (self.foto.foto.name, self.foto.foto_thumbnail.name, self.lista.arquivo.name):
            self.assertNotIn('Maria', caminho)
            self.assertNotIn('Joao', caminho)
        self.assertTrue(self.foto.foto.name.startswith('fotos/'))
        self.assertTrue(self.lista.arquivo.name.startswith('listas_presenca/'))

    def test_sessoes_e_log_admin_vazios(self):
        with connection.cursor() as cur:
            cur.execute(
                "INSERT INTO django_session (session_key, session_data, expire_date) "
                "VALUES ('abc', 'x', now() + interval '1 day')"
            )
        _executar_arquivo_sql(SQL_ANONIMIZAR)
        with connection.cursor() as cur:
            cur.execute('SELECT count(*) FROM django_session')
            self.assertEqual(cur.fetchone()[0], 0)
            cur.execute('SELECT count(*) FROM django_admin_log')
            self.assertEqual(cur.fetchone()[0], 0)

    def test_idempotente(self):
        _executar_arquivo_sql(SQL_ANONIMIZAR)
        _executar_arquivo_sql(SQL_ANONIMIZAR)
        self.equipe.refresh_from_db()
        self.assertEqual(self.equipe.nome, f'Pessoa {self.equipe.pk}')

    def _verificar_dados_pessoais(self):
        sql = SQL_ANONIMIZAR.read_text(encoding='utf-8').split(
            '-- Verificação: deve retornar zero linhas.', 1
        )[1]
        with connection.cursor() as cur:
            cur.execute(sql)
            return cur.fetchall()

    def test_verificacao_nao_retorna_contagens_zeradas(self):
        _executar_arquivo_sql(SQL_ANONIMIZAR)

        self.assertEqual(self._verificar_dados_pessoais(), [])

    def test_verificacao_identifica_tabelas_com_dados_pessoais(self):
        from allauth.account.models import EmailAddress
        EmailAddress.objects.create(user=self.user, email='maria@exemplo.org', primary=True, verified=True)
        encontrados = self._verificar_dados_pessoais()

        self.assertEqual(
            {tabela for tabela, quantidade in encontrados if quantidade > 0},
            {
                'auth_user',
                'account_emailaddress',
                'ieb_equipe',
                'ieb_indigena',
                'ieb_ais',
                'ieb_professores',
                'ieb_atividaderegistro',
                'ieb_atividaderegistrofoto',
                'ieb_atividaderegistrolistapresenca',
            },
        )


class P1EstadoDadosSqlTest(TestCase):
    """As consultas de medição devem executar sobre o esquema atual.

    Cada consulta é separada por um marcador `-- @@ <nome>` para que o
    script shell e este teste possam rodá-las uma a uma.
    """

    def _consultas(self):
        texto = SQL_P1.read_text(encoding='utf-8')
        # re.split com grupo devolve [cabeçalho, nome1, sql1, nome2, sql2, ...]
        partes = re.split(r'^-- @@ (\S+)[ \t]*$', texto, flags=re.MULTILINE)
        nomes, sqls = partes[1::2], partes[2::2]
        return {nome: sql for nome, sql in zip(nomes, sqls) if sql.strip()}

    def test_arquivo_existe(self):
        self.assertTrue(SQL_P1.exists(), SQL_P1)

    def test_todas_as_consultas_executam(self):
        consultas = self._consultas()
        esperadas = {
            'orfaos_por_satelite', 'orfaos_pessoas_classificados',
            'indicador_codigo_duplicado', 'metas_sobrepostas',
            'metas_fin_sobrepostas', 'registros_local_ti',
            'registros_incoerentes', 'finalizados_sem_pessoas',
            'volumes',
        }
        self.assertTrue(esperadas.issubset(consultas), esperadas - set(consultas))
        with connection.cursor() as cur:
            for nome, sql in consultas.items():
                with self.subTest(consulta=nome):
                    cur.execute(sql)
                    cur.fetchall()


class DumpProducaoPermissionsTest(TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.root = Path(self.tempdir.name)
        self.script = self.root / 'docker' / 'scripts' / 'dump_producao.sh'
        self.script.parent.mkdir(parents=True)
        shutil.copyfile(
            Path(__file__).resolve().parents[3] / 'docker' / 'scripts' / 'dump_producao.sh',
            self.script,
        )
        (self.root / '.env').write_text(
            'POSTGRES_DB=terralab_test\nPOSTGRES_USER=terralab_test\n',
            encoding='utf-8',
        )
        self.bin_dir = self.root / 'bin'
        self.bin_dir.mkdir()
        docker = self.bin_dir / 'docker'
        docker.write_text(
            '#!/usr/bin/env python3\n'
            'import glob, os, stat, sys\n'
            'target = os.environ["DUMP_TARGET"]\n'
            'pattern = os.path.join(\n'
            '    os.path.dirname(target), "." + os.path.basename(target) + ".tmp.*"\n'
            ')\n'
            'temporary = glob.glob(pattern)\n'
            'mode = stat.S_IMODE(os.stat(temporary[0]).st_mode) if temporary else None\n'
            'with open(os.environ["OBSERVED_MODE"], "w") as result:\n'
            '    result.write("" if mode is None else format(mode, "04o"))\n'
            'if os.environ.get("FAKE_DOCKER_FAIL") == "1":\n'
            '    sys.exit(7)\n'
            'sys.stdout.buffer.write(b"database dump")\n',
            encoding='utf-8',
        )
        docker.chmod(0o755)
        self.target = self.root / 'database.dump'
        self.observed_mode = self.root / 'observed-mode'

    def _run_dump(self, fail=False):
        env = os.environ.copy()
        env.update({
            'PATH': f'{self.bin_dir}:{env["PATH"]}',
            'DUMP_TARGET': str(self.target),
            'OBSERVED_MODE': str(self.observed_mode),
            'FAKE_DOCKER_FAIL': '1' if fail else '0',
        })
        return subprocess.run(
            ['bash', str(self.script), str(self.target)],
            cwd=self.root,
            env=env,
            text=True,
            capture_output=True,
            preexec_fn=lambda: os.umask(0o022),
            check=False,
        )

    def _temporary_dumps(self):
        return list(self.root.glob('.database.dump.tmp.*'))

    def test_novo_dump_temporario_e_saida_final_sao_restritos(self):
        result = self._run_dump()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.observed_mode.read_text(), '0600')
        self.assertEqual(stat.S_IMODE(self.target.stat().st_mode), 0o600)
        self.assertEqual(self.target.read_bytes(), b'database dump')
        self.assertEqual(self._temporary_dumps(), [])

    def test_destino_existente_e_restrito_antes_de_exportar_e_preservado_na_falha(self):
        self.target.write_bytes(b'dump anterior')
        self.target.chmod(0o644)

        result = self._run_dump(fail=True)

        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.observed_mode.read_text(), '0600')
        self.assertEqual(stat.S_IMODE(self.target.stat().st_mode), 0o600)
        self.assertEqual(self.target.read_bytes(), b'dump anterior')
        self.assertEqual(self._temporary_dumps(), [])

    def test_link_simbolico_e_rejeitado_sem_alterar_o_alvo(self):
        real_target = self.root / 'private-data'
        real_target.write_bytes(b'nao tocar')
        real_target.chmod(0o644)
        self.target.symlink_to(real_target)

        result = self._run_dump()

        self.assertNotEqual(result.returncode, 0)
        self.assertIn('link simbólico', result.stderr)
        self.assertEqual(stat.S_IMODE(real_target.stat().st_mode), 0o644)
        self.assertEqual(real_target.read_bytes(), b'nao tocar')
