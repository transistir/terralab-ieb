"""Issue #63.1 — infraestrutura: /media/ no Django, no nginx e no compose (T29–T31).

Nenhum teste usa skip/skipUnless: os arquivos chegam a /app (o
.dockerignore não exclui docker/ nem docker-compose*.yml); se faltarem,
o teste falha abertamente (plano v2 §5).
"""
import importlib
import os
import re
import subprocess
import tempfile
from pathlib import Path

from django.test import SimpleTestCase, override_settings
from django.urls import Resolver404, clear_url_caches, resolve, set_urlconf

import ieb_project.urls

_RAIZ_REPO = Path(__file__).resolve().parents[3]
_SCRIPT_NGINX = _RAIZ_REPO / 'docker' / 'nginx' / '10-generate-nginx-conf.sh'
_COMPOSE = _RAIZ_REPO / 'docker-compose.yml'
_COMPOSE_HTTPS = _RAIZ_REPO / 'docker-compose.https.yml'

# Regex do bloco novo (v2 §2.6), aplicada ao texto sem linhas de comentário.
_RE_BLOCO_MEDIA_404 = r'location\s+\^~\s+/media/\s*\{\s*return\s+404;\s*\}'


def _bloco_servico(texto, nome):
    """Extrai o bloco `  <nome>:` do YAML por indentação de 2 espaços."""
    linhas = texto.splitlines()
    inicio = None
    for i, linha in enumerate(linhas):
        if re.fullmatch(rf'  {re.escape(nome)}:', linha):
            inicio = i
            break
    if inicio is None:
        return None
    fim = len(linhas)
    for j in range(inicio + 1, len(linhas)):
        if re.match(r'^( {2}\S|\S)', linhas[j]):
            fim = j
            break
    return '\n'.join(linhas[inicio:fim])


class MediaNaoServidaPeloDjangoTest(SimpleTestCase):
    """T29: com DEBUG=True e arquivo real, /media/ não é rota do Django."""

    def test_media_nao_servida_pelo_django_mesmo_em_debug(self):
        """T29: resolve('/media/…') → Resolver404 e GET → 404 (hoje: 200)."""

        def _restaurar_urlconf():
            # Depois de o override já ter saído: volta o módulo original.
            importlib.reload(ieb_project.urls)
            clear_url_caches()
            set_urlconf(None)

        # Registrado ANTES do `with`, então roda por último (v2, CHANGES 5).
        self.addCleanup(_restaurar_urlconf)
        with tempfile.TemporaryDirectory() as tmp:
            media = Path(tmp) / 'media'
            (media / 'fotos').mkdir(parents=True)
            (media / 'fotos' / 'real.jpg').write_bytes(
                b'\xff\xd8\xff\xe0-SEGREDO-MEDIA-DEBUG')
            with override_settings(DEBUG=True, MEDIA_ROOT=str(media)):
                importlib.reload(ieb_project.urls)
                clear_url_caches()
                r = self.client.get('/media/fotos/real.jpg')
                self.assertEqual(r.status_code, 404)  # hoje: 200 (RED-c)
                if r.streaming:
                    r.close()
                with self.assertRaises(Resolver404):
                    resolve('/media/fotos/real.jpg',
                            urlconf=ieb_project.urls)


class NginxScriptNaoServeMediaTest(SimpleTestCase):
    """T30: o conf gerado nos 3 modos devolve 404 em /media/."""

    def test_nginx_script_nao_serve_media(self):
        """T30: bloco ^~ /media/ → return 404; sem alias de mídia."""
        script = _SCRIPT_NGINX.read_text(encoding='utf-8')
        # Ponto de teste: sem NGINX_CONF_FILE o teste gravaria em /etc.
        self.assertIn('NGINX_CONF_FILE', script)
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            conf = tmp_path / 'default.conf'
            cert = tmp_path / 'fullchain.pem'
            chave = tmp_path / 'privkey.pem'
            cert.write_bytes(b'---CERT-TESTE---')
            chave.write_bytes(b'---CHAVE-TESTE---')
            base = {'PATH': os.environ['PATH'],
                    'NGINX_CONF_FILE': str(conf)}
            modos = (
                ('dev', {'TLS_DEV_MODE': 'true', 'DOMAIN': ''}),
                ('https', {'TLS_DEV_MODE': 'false',
                           'DOMAIN': 'exemplo.test',
                           'SSL_CERTIFICATE': str(cert),
                           'SSL_CERTIFICATE_KEY': str(chave)}),
                ('sem_cert', {'TLS_DEV_MODE': 'false',
                              'DOMAIN': 'exemplo.test',
                              'SSL_CERTIFICATE': str(tmp_path / 'ausente.pem'),
                              'SSL_CERTIFICATE_KEY':
                                  str(tmp_path / 'ausente.key')}),
            )
            for nome, extras in modos:
                with self.subTest(modo=nome):
                    subprocess.run(['sh', str(_SCRIPT_NGINX)],
                                   env={**base, **extras}, check=True,
                                   capture_output=True, timeout=10)
                    texto = conf.read_text(encoding='utf-8')
                    sem_comentarios = re.sub(r'(?m)^\s*#.*$', '', texto)
                    self.assertEqual(
                        len(re.findall(_RE_BLOCO_MEDIA_404,
                                       sem_comentarios)), 1)
                    self.assertNotIn('/app/media', texto)
                    self.assertIn('alias /app/staticfiles/;', texto)
                    self.assertIn('proxy_pass http://django:8000;', texto)
                    if nome == 'https':
                        self.assertIn('listen 443 ssl;', texto)


class ComposeSemVolumeMediaTest(SimpleTestCase):
    """T31: nginx sem volume de mídia; django mantém; override não reintroduz."""

    def test_compose_nginx_sem_volume_media(self):
        """T31: `media:/app/media` fora do nginx e dentro do django."""
        self.assertTrue(_COMPOSE.exists(), _COMPOSE)
        compose = _COMPOSE.read_text(encoding='utf-8')
        bloco_nginx = _bloco_servico(compose, 'nginx')
        bloco_django = _bloco_servico(compose, 'django')
        self.assertIsNotNone(bloco_nginx, 'bloco nginx:')
        self.assertIsNotNone(bloco_django, 'bloco django:')
        self.assertNotIn('media:/app/media', bloco_nginx)  # hoje: presente
        self.assertIn('media:/app/media', bloco_django)
        self.assertTrue(_COMPOSE_HTTPS.exists(), _COMPOSE_HTTPS)
        bloco_nginx_https = _bloco_servico(
            _COMPOSE_HTTPS.read_text(encoding='utf-8'), 'nginx')
        self.assertIsNotNone(bloco_nginx_https, 'bloco nginx: no https')
        self.assertNotIn('media:/app/media', bloco_nginx_https)
