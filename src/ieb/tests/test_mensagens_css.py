"""Issue #69 — contrato de valores do mensagens.css e paridade com form_v2.css.

Cobre T11 e T12 do plano (/tmp/plan-69.md §3 + /tmp/plan-69-v2.md §3).
Etapa RED: `mensagens.css` ainda não existe (criado no Dispatch 2).
SimpleTestCase: não usa banco.
"""
import re
from pathlib import Path

from django.contrib.staticfiles import finders
from django.test import SimpleTestCase

CSS = 'ieb/css/mensagens.css'

# Valores conferidos no bloco /* ---- Messages ---- */ do form_v2.css:39-58.
# Enquanto o split do form_v2.css (491 linhas) não acontecer, o v2 mantém a
# sua cópia — a paridade entre as duas fontes é travada pelo T12.
ESPERADO = {
    '.messages-wrapper': {'margin-bottom': '20px'},
    '.message': {'padding': '12px 16px', 'border-radius': '8px',
                 'margin-bottom': '10px', 'font-size': '0.9rem'},
    '.message.success': {'background': '#d4edda', 'color': '#155724',
                         'border': '1px solid #c3e6cb'},
    '.message.error': {'background': '#f8d7da', 'color': '#721c24',
                       'border': '1px solid #f5c6cb'},
}


def _declaracoes(texto, seletor):
    """Extrai as declarações do bloco `seletor { ... }` como dict normalizado.

    A regex exige `\\s*\\{` logo depois do seletor, então `.message` não casa
    com `.message.success {` nem com `.messages-wrapper {`. Regra ausente ou
    vazia devolve {} — que é != do esperado e falha.
    """
    m = re.search(re.escape(seletor) + r'\s*\{([^}]*)\}', texto)
    if not m:
        return {}
    regras = {}
    for bruto in m.group(1).split(';'):
        bruto = bruto.strip()
        if not bruto or ':' not in bruto:
            continue
        prop, valor = bruto.split(':', 1)
        regras[prop.strip().lower()] = ' '.join(valor.split()).lower()
    return regras


class MensagensCssTest(SimpleTestCase):
    """Valores reais e paridade das regras de mensagens (Issue #69)."""

    def test_mensagens_css_tem_valores_do_form_v2(self):
        """T11 (critério 11): mensagens.css tem os valores atuais do form v2."""
        path = finders.find(CSS)
        self.assertIsNotNone(
            path, f'{CSS} não encontrado pelos staticfiles finders')
        css = Path(path).read_text(encoding='utf-8')
        for seletor, esperado in ESPERADO.items():
            self.assertEqual(_declaracoes(css, seletor), esperado, seletor)

    def test_mensagens_css_em_paridade_com_form_v2_css(self):
        """T12 (critério 11): mensagens.css é igual ao bloco Messages do form_v2.css."""
        path_msgs = finders.find(CSS)
        self.assertIsNotNone(
            path_msgs, f'{CSS} não encontrado pelos staticfiles finders')
        mensagens = Path(path_msgs).read_text(encoding='utf-8')
        path_v2 = finders.find('ieb/css/form_v2.css')
        self.assertIsNotNone(path_v2)
        v2 = Path(path_v2).read_text(encoding='utf-8')
        for seletor in ESPERADO:
            self.assertEqual(
                _declaracoes(mensagens, seletor),
                _declaracoes(v2, seletor),
                seletor,
            )
        # Âncora: o v2 não mudou de valores.
        self.assertEqual(_declaracoes(v2, '.message'), ESPERADO['.message'])
