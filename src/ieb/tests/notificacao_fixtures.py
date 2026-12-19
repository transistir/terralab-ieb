"""Fixtures dos testes da notificação de finalização (Issue #68).

Módulo de apoio: sem prefixo `test*`, não é descoberto pelo runner.
"""
import contextlib
import json
import os
import tempfile
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.test import Client

from ieb.models import Atividade, AtividadeRegistro, Componente, Projeto

from .helpers import ATIVIDADES_TEST_DATA, _vincular_usuario_equipe

DESCRICAO_FINALIZAVEL = (
    'r-fin com descricao longa suficiente para passar validacao '
    'de oitenta caracteres exigida.'
)


class NotificacaoFixtureMixin:
    """Dev danida + autor vinculado a equipe + rascunho completo por teste."""

    @classmethod
    def setUpTestData(cls):
        from django.core.management import call_command
        cls._tmp = tempfile.NamedTemporaryFile('w', delete=False, suffix='.json')
        json.dump(ATIVIDADES_TEST_DATA, cls._tmp)
        cls._tmp.close()
        call_command('setup_dados_dev_danida', json=cls._tmp.name, verbosity=0)

        User = get_user_model()
        cls.autor, _ = User.objects.get_or_create(
            username='autor-notif', defaults={'is_active': True})
        cls.autor.set_password('x')
        cls.autor.save()
        _vincular_usuario_equipe(cls.autor)

    @classmethod
    def tearDownClass(cls):
        try:
            os.unlink(cls._tmp.name)
        except FileNotFoundError:
            pass
        super().tearDownClass()

    def setUp(self):
        self.client = Client(enforce_csrf_checks=False)
        self.projeto = Projeto.objects.first()
        self.comp = Componente.objects.filter(projeto=self.projeto).first()
        self.atv = Atividade.objects.filter(componente__projeto=self.projeto).first()
        # Espelha a derivação do form: equipe_projeto vem do vínculo do autor.
        self.rascunho = AtividadeRegistro.objects.create(
            projeto=self.projeto, componente=self.comp, atividade=self.atv,
            data_inicio='2026-01-01', data_final='2026-01-10',
            descricao=DESCRICAO_FINALIZAVEL, local='L', usuario=self.autor,
            email_organizacao='org@parceiro.org',
            equipe_projeto=self.autor.membroequipe.equipe.equipeprojeto_set.get(
                projeto=self.projeto),
        )

    @property
    def PAYLOAD_FINALIZAR_V2(self):
        """Payload de criação v2 com finalizar (test_form_v2_a1_email_mon.py)."""
        return {
            'projeto': str(self.projeto.pk),
            'componente': str(self.comp.pk),
            'atividade': str(self.atv.pk),
            'data_inicio': '2026-01-01',
            'data_final': '2026-01-10',
            'descricao': DESCRICAO_FINALIZAVEL,
            'local': 'L',
            'email_organizacao': 'org@parceiro.org',
            'submit_action': 'finalizar',
        }

    @contextlib.contextmanager
    def _mock_envio(self, **kwargs):
        """Um único MagicMock nos dois bindings de enviar_email_notificacao.

        - ieb.views.helpers_notificacao.enviar_email_notificacao (caminho real)
        - ieb.views.helpers.enviar_email_notificacao (guarda: desde a D4 o hub
          não importa mais a função; se alguém reintroduzir a chamada pelo
          hub, T2 passa a contar 2 envios e falha)
        """
        mock = MagicMock(**kwargs)
        with patch('ieb.views.helpers_notificacao.enviar_email_notificacao', mock):
            with patch('ieb.views.helpers.enviar_email_notificacao', mock):
                yield mock
