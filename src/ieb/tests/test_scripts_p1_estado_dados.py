import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

from django.test import SimpleTestCase


ROOT = Path(__file__).resolve().parents[3]
SQL_P1 = ROOT / 'src' / 'ieb' / 'sql' / 'p1_estado_dados.sql'


class P1EstadoDadosScriptTest(SimpleTestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.root = Path(self.tempdir.name)
        self.script = self.root / 'docker' / 'scripts' / 'p1_estado_dados.sh'
        self.script.parent.mkdir(parents=True)
        shutil.copyfile(
            ROOT / 'docker' / 'scripts' / 'p1_estado_dados.sh',
            self.script,
        )
        sql_destino = self.root / 'src' / 'ieb' / 'sql' / 'p1_estado_dados.sql'
        sql_destino.parent.mkdir(parents=True)
        shutil.copyfile(SQL_P1, sql_destino)
        (self.root / '.env').write_text(
            'POSTGRES_DB=terralab_test\nPOSTGRES_USER=terralab_test\n',
            encoding='utf-8',
        )
        self.bin_dir = self.root / 'bin'
        self.bin_dir.mkdir()
        self.call_log = self.root / 'calls.jsonl'
        docker = self.bin_dir / 'docker'
        docker.write_text(
            '#!/usr/bin/env python3\n'
            'import json, os, sys\n'
            'args = sys.argv[1:]\n'
            'sql = sys.stdin.read()\n'
            'log = os.environ["DOCKER_CALL_LOG"]\n'
            'with open(log, "a", encoding="utf-8") as calls:\n'
            '    calls.write(json.dumps({"args": args, "sql": sql}) + "\\n")\n'
            'call_number = sum(1 for _ in open(log, encoding="utf-8"))\n'
            'if call_number == int(os.environ.get("FAIL_ON_CALL", "0")):\n'
            '    sys.exit(17)\n'
            'print("fake psql result")\n',
            encoding='utf-8',
        )
        docker.chmod(0o755)

    def _run_script(self, fail_on_call=0):
        env = os.environ.copy()
        env.update({
            'PATH': f'{self.bin_dir}:{env["PATH"]}',
            'DOCKER_CALL_LOG': str(self.call_log),
            'FAIL_ON_CALL': str(fail_on_call),
        })
        return subprocess.run(
            ['bash', str(self.script)],
            cwd=self.root,
            env=env,
            text=True,
            capture_output=True,
            check=False,
        )

    def _calls(self):
        return [
            json.loads(line)
            for line in self.call_log.read_text(encoding='utf-8').splitlines()
        ]

    def _expected_queries(self):
        source = SQL_P1.read_text(encoding='utf-8')
        markers = list(re.finditer(r'^-- @@ (\S+)[ \t]*\n', source, re.MULTILINE))
        return [
            source[marker.end():markers[index + 1].start() if index + 1 < len(markers) else len(source)]
            for index, marker in enumerate(markers)
        ]

    def test_envia_as_nove_consultas_completas_ao_psql(self):
        result = self._run_script()

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(len(self._calls()), 9)
        self.assertEqual(
            [call['sql'] for call in self._calls()],
            self._expected_queries(),
        )
        for heading in (
            'volumes',
            'orfaos_por_satelite',
            'orfaos_pessoas_classificados',
            'indicador_codigo_duplicado',
            'metas_sobrepostas',
            'metas_fin_sobrepostas',
            'registros_local_ti',
            'registros_incoerentes',
            'finalizados_sem_pessoas',
        ):
            self.assertIn(f'## {heading}', result.stdout)

        volumes = self._calls()[0]['sql']
        self.assertIn("SELECT 'projeto' AS tabela", volumes)
        self.assertIn("UNION ALL SELECT 'registro_finalizado_ativo'", volumes)
        self.assertIn("UNION ALL SELECT 'registro_deletado'", volumes)

        metas = self._calls()[4]['sql']
        self.assertIn('daterange(coalesce(a.data_inicio', metas)
        self.assertIn('&& daterange(coalesce(b.data_inicio', metas)

    def test_falha_de_consulta_interrompe_o_relatorio(self):
        result = self._run_script(fail_on_call=3)

        self.assertEqual(result.returncode, 17)
        self.assertEqual(len(self._calls()), 3)
