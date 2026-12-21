import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from django.test import SimpleTestCase


class RestaurarAnonimizadoScriptTest(SimpleTestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.root = Path(self.tempdir.name)
        self.script = self.root / 'docker' / 'scripts' / 'restaurar_anonimizado.sh'
        self.script.parent.mkdir(parents=True)
        shutil.copyfile(
            Path(__file__).resolve().parents[3]
            / 'docker' / 'scripts' / 'restaurar_anonimizado.sh',
            self.script,
        )
        (self.root / '.env').write_text(
            'POSTGRES_DB=terralab_test\nPOSTGRES_USER=terralab_test\n',
            encoding='utf-8',
        )
        sql_dir = self.root / 'src' / 'ieb' / 'sql'
        sql_dir.mkdir(parents=True)
        (sql_dir / 'anonimizar.sql').write_text(
            'SELECT 1;\n',
            encoding='utf-8',
        )
        self.dump = self.root / 'production.dump'
        self.dump.write_bytes(b'fake dump')
        self.bin_dir = self.root / 'bin'
        self.bin_dir.mkdir()
        self.call_log = self.root / 'calls.jsonl'
        docker = self.bin_dir / 'docker'
        docker.write_text(
            '#!/usr/bin/env python3\n'
            'import json, os, sys\n'
            'args = sys.argv[1:]\n'
            'joined = " ".join(args)\n'
            'log = os.environ["DOCKER_CALL_LOG"]\n'
            'with open(log, "a", encoding="utf-8") as calls:\n'
            '    calls.write(json.dumps(args) + "\\n")\n'
            'stage = os.environ.get("FAIL_STAGE", "")\n'
            'if stage in ("restore", "cleanup") and "pg_restore" in args:\n'
            '    sys.exit(31)\n'
            'if stage == "sql" and "--single-transaction" in args:\n'
            '    sys.exit(32)\n'
            'if stage == "cleanup" and "DROP DATABASE IF EXISTS" in joined:\n'
            '    prior_drops = sum(\n'
            '        "DROP DATABASE IF EXISTS" in " ".join(json.loads(line))\n'
            '        for line in open(log, encoding="utf-8")\n'
            '    )\n'
            '    if prior_drops > 1:\n'
            '        sys.exit(33)\n'
            'if "VERIFY_REMAINING" in os.environ and "--single-transaction" in args:\n'
            '    sys.stdout.write(os.environ["VERIFY_REMAINING"])\n',
            encoding='utf-8',
        )
        docker.chmod(0o755)

    def _run_script(self, fail_stage='', remaining=''):
        env = os.environ.copy()
        env.update({
            'PATH': f'{self.bin_dir}:{env["PATH"]}',
            'DOCKER_CALL_LOG': str(self.call_log),
            'FAIL_STAGE': fail_stage,
            'VERIFY_REMAINING': remaining,
        })
        return subprocess.run(
            ['bash', str(self.script), str(self.dump)],
            cwd=self.root,
            env=env,
            text=True,
            capture_output=True,
            check=False,
        )

    def _calls(self):
        if not self.call_log.exists():
            return []
        return [
            json.loads(line)
            for line in self.call_log.read_text(encoding='utf-8').splitlines()
        ]

    def _cleanup_attempts(self):
        return [
            args for args in self._calls()
            if 'DROP DATABASE IF EXISTS "terralab_test_prod_anon";' in args
        ]

    def test_sucesso_mantem_banco_anonimizado(self):
        result = self._run_script()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('banco terralab_test_prod_anon anonimizado', result.stdout)
        self.assertEqual(len(self._cleanup_attempts()), 1)

    def test_falha_na_restauracao_remove_banco_parcial(self):
        result = self._run_script(fail_stage='restore')

        self.assertEqual(result.returncode, 31)
        self.assertIn('removendo o banco temporário', result.stderr)
        self.assertEqual(len(self._cleanup_attempts()), 2)

    def test_falha_na_anonimizacao_remove_banco_com_dados_brutos(self):
        result = self._run_script(fail_stage='sql')

        self.assertEqual(result.returncode, 32)
        self.assertIn('removendo o banco temporário', result.stderr)
        self.assertEqual(len(self._cleanup_attempts()), 2)

    def test_verificacao_com_dados_restantes_remove_banco(self):
        result = self._run_script(remaining='dados pessoais restantes')

        self.assertEqual(result.returncode, 2)
        self.assertIn('dados pessoais restantes', result.stderr)
        self.assertEqual(len(self._cleanup_attempts()), 2)

    def _escrever_env(self, nome_banco):
        (self.root / '.env').write_text(
            f'POSTGRES_DB={nome_banco}\nPOSTGRES_USER=terralab_test\n', encoding='utf-8',
        )

    def test_nome_que_passa_de_63_bytes_e_rejeitado_antes_de_qualquer_drop(self):
        self._escrever_env('a' * 60)

        result = self._run_script()

        self.assertNotEqual(result.returncode, 0)
        self.assertIn('63', result.stderr)
        self.assertEqual(self._calls(), [])

    def test_nome_com_caracteres_invalidos_e_rejeitado(self):
        self._escrever_env('terralab-Test')

        result = self._run_script()

        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self._calls(), [])

    def test_falha_na_limpeza_alerta_que_dados_brutos_podem_permanecer(self):
        result = self._run_script(fail_stage='cleanup')

        self.assertEqual(result.returncode, 31)
        self.assertIn('pode conter dados pessoais brutos', result.stderr)
        self.assertEqual(len(self._cleanup_attempts()), 2)
