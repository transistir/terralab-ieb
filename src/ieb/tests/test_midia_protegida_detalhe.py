"""Issue #63.1 — detalhe do registro e regra provisória (T22–T28).

RED-c: T22–T25 e T27 afirmam comportamento que o código atual não tem
(links /media/ hoje) e falham por asserção. T26 é RED-a: o import de
`user_pode_ver_anexos` acontece dentro do teste (ImportError). T28 é
guarda e passa hoje (plano v2 §5).
"""
import re
from pathlib import Path

from django.core.files.base import ContentFile
from django.template.loader import render_to_string
from django.test import TestCase
from django.urls import reverse

from ieb.models import AtividadeRegistroListaPresenca

from .midia_fixtures import MidiaFixtureMixin

# Aviso do detalhe quando o usuário não pode ver anexos (v1 §3, item 3).
# A asserção usa o trecho sem a primeira palavra, para não depender da
# capitalização da frase no template.
AVISO_ANEXOS = 'apenas para a equipe do projeto e administradores'


class MidiaProtegidaDetalheTest(MidiaFixtureMixin, TestCase):
    """O detalhe aponta para as rotas protegidas por perfil."""

    def _url_detalhe(self, registro=None):
        return reverse('atividade_registro_detalhe',
                       kwargs={'pk': (registro or self.finalizado).pk})

    def _corpo_detalhe(self, usuario, registro=None):
        self.client.force_login(usuario)
        r = self.client.get(self._url_detalhe(registro))
        self.assertEqual(r.status_code, 200)
        return r.content.decode()

    # ─── T22: membro vê as URLs protegidas, nunca /media/ ───

    def test_detalhe_membro_links_protegidos(self):
        """T22: lightbox, miniatura e lista apontam para /ieb/midia/..."""
        corpo = self._corpo_detalhe(self.membro)
        self.assertIn(f'/ieb/midia/foto/{self.foto_fin.pk}/', corpo)
        self.assertIn(f'/ieb/midia/foto/{self.foto_fin.pk}/miniatura/', corpo)
        self.assertIn(
            f'/ieb/midia/lista-presenca/{self.lista_fin.pk}/', corpo)
        self.assertNotIn('/media/', corpo)

    # ─── T23: sem papel → sem links, sem nomes, com aviso ───

    def test_detalhe_sem_papel_sem_links_nem_nomes(self):
        """T23: `sem_papel` no finalizado → 200 sem links nem nomes."""
        corpo = self._corpo_detalhe(self.sem_papel)
        self.assertNotIn('/ieb/midia/', corpo)
        self.assertNotIn('/media/', corpo)
        nome_lista = self.lista_fin.arquivo.name
        self.assertNotIn(nome_lista[20:], corpo)  # cauda do slice:"20:"
        self.assertNotIn('fin-foto.jpg', corpo)
        # a seção de listas inteira some, inclusive o título com a contagem
        self.assertNotIn('Listas de Presença (', corpo)
        self.assertIn(AVISO_ANEXOS, corpo)

    # ─── T24: admin vê as URLs protegidas ───

    def test_detalhe_admin_ve_links(self):
        """T24: admin vê as 3 URLs protegidas no detalhe."""
        corpo = self._corpo_detalhe(self.admin)
        self.assertIn(f'/ieb/midia/foto/{self.foto_fin.pk}/', corpo)
        self.assertIn(f'/ieb/midia/foto/{self.foto_fin.pk}/miniatura/', corpo)
        self.assertIn(
            f'/ieb/midia/lista-presenca/{self.lista_fin.pk}/', corpo)

    # ─── T25: <embed> só para PDF ───

    def test_embed_so_para_pdf(self):
        """T25: lista .html aparece só como link, sem <embed>, e o <a> tem
        conteúdo textual visível (não é vazio)."""
        item = AtividadeRegistroListaPresenca(
            atividade_registro=self.finalizado)
        item.arquivo.save('x.html',
                          ContentFile(b'<script>alert(1)</script>'), save=True)
        corpo = self._corpo_detalhe(self.membro)
        url_html = f'/ieb/midia/lista-presenca/{item.pk}/'
        self.assertIn(url_html, corpo)  # RED-c: hoje é /media/…
        self.assertNotIn(f'{url_html}#toolbar=0', corpo)
        url_pdf = f'/ieb/midia/lista-presenca/{self.lista_fin.pk}/'
        self.assertIn(f'{url_pdf}#toolbar=0', corpo)  # PDF continua com embed
        # o link da lista não-PDF tem texto dentro do <a>; pinado ao pk do
        # item .html, pois `\S` casaria até com o `<` do <embed> no <a> do PDF
        self.assertIsNotNone(
            re.search(
                rf'<a[^>]*href="[^"]*lista-presenca/{item.pk}/[^"]*"'
                rf'[^>]*>\s*\S[^<]*</a>', corpo))

    # ─── T26: matriz da regra provisória (unitário) ───

    def test_matriz_user_pode_ver_anexos(self):
        """T26: matriz da v1 §2.4 + colega_a no rascunho + autor sem vínculo."""
        from django.contrib.auth.models import AnonymousUser
        from ieb.utils.permissoes import user_pode_ver_anexos  # RED-a

        self.assertFalse(user_pode_ver_anexos(AnonymousUser(), self.finalizado))
        self.assertFalse(user_pode_ver_anexos(self.sem_equipe, self.finalizado))
        self.assertFalse(user_pode_ver_anexos(self.sem_papel, self.finalizado))
        self.assertTrue(user_pode_ver_anexos(self.membro, self.finalizado))
        self.assertTrue(user_pode_ver_anexos(self.colega, self.finalizado))
        self.assertFalse(user_pode_ver_anexos(self.colega, self.rascunho))
        self.assertTrue(user_pode_ver_anexos(self.colega_a, self.rascunho))
        self.assertTrue(user_pode_ver_anexos(self.admin, self.rascunho))
        self.assertFalse(user_pode_ver_anexos(self.membro, self.excluido))
        # sem herança pai→subprojeto: equipe de P não vê registro de S
        self.assertFalse(user_pode_ver_anexos(self.membro, self.sub))
        # autor sem vínculo (derivado do membro no próprio teste)
        self.membro.membroequipe.delete()
        # as chamadas acima já cachearam user.membroequipe na instância;
        # recarregar do banco, senão get_membro_equipe devolve a equipe
        # antiga apagada e o False viraria True
        self.membro.refresh_from_db()
        self.assertFalse(user_pode_ver_anexos(self.membro, self.rascunho))

    # ─── T27: nenhum template usa .url de anexo ───

    def test_templates_sem_url_direta_de_anexo(self):
        """T27: sem foto.url / foto_thumbnail.url / arquivo.url em templates."""
        raiz = Path(__file__).resolve().parents[1] / 'templates'
        ofenso = []
        for arq in sorted(raiz.rglob('*.html')):
            texto = arq.read_text(encoding='utf-8')
            for alvo in ('foto.url', 'foto_thumbnail.url', 'arquivo.url'):
                if alvo in texto:
                    ofenso.append(f'{arq.relative_to(raiz)}: {alvo}')
        self.assertEqual(ofenso, [])

    # ─── T28 (guarda): o PDF segue lendo o caminho no disco ───

    def test_pdf_template_usa_path(self):
        """T28: atividade_registro_pdf.html continua com foto.foto.path."""
        html = render_to_string('atividade_registro_pdf.html', {
            'atividade_registro': self.finalizado,
            'fotos': self.finalizado.fotos_set.all(),
            'listas_presenca': self.finalizado.listas_presenca_set.all(),
        })
        self.assertIn(str(self.foto_fin.foto.path), html)
        self.assertNotIn('/ieb/midia/', html)
