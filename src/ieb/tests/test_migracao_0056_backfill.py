"""Issue #68 — B1–B5: backfill da migration 0056 (marcar_finalizados_existentes).

Teste unitário da função com o registry real de apps. O módulo da migration
não existe na fase RED: o import tardio fica dentro de `_backfill()`, chamado
por cada teste, para que cada um falhe individualmente (ModuleNotFoundError)
e não o módulo inteiro.
"""
import importlib
from datetime import timedelta

import django.apps

from django.test import TestCase
from django.utils import timezone

from ieb.models import AtividadeRegistro

from .notificacao_fixtures import NotificacaoFixtureMixin, DESCRICAO_FINALIZAVEL

MODULO_0056 = 'ieb.migrations.0056_atividaderegistro_notificacao_enviada_em'


class Migracao0056BackfillTest(NotificacaoFixtureMixin, TestCase):
    """B1–B5: quem recebe notificacao_enviada_em no deploy."""

    def _backfill(self):
        mod = importlib.import_module(MODULO_0056)
        mod.marcar_finalizados_existentes(django.apps.apps, None)

    # ─── B1: finalizado ativo com finalizado_em ───

    def test_backfill_marca_finalizado_ativo_com_finalizado_em(self):
        """B1: notificacao_enviada_em = finalizado_em."""
        finalizado_em = timezone.now() - timedelta(hours=2)
        AtividadeRegistro.objects.filter(pk=self.rascunho.pk).update(
            status=AtividadeRegistro.STATUS_FINALIZADO,
            finalizado_em=finalizado_em,
        )
        self._backfill()
        registro = AtividadeRegistro.all_objects.get(pk=self.rascunho.pk)
        self.assertEqual(registro.notificacao_enviada_em, finalizado_em)

    # ─── B2: finalizado soft-deletado também é marcado ───

    def test_backfill_marca_finalizado_soft_deletado(self):
        """B2: _base_manager alcança soft-deletados (marcador = finalizado_em)."""
        AtividadeRegistro.objects.filter(pk=self.rascunho.pk).update(
            status=AtividadeRegistro.STATUS_FINALIZADO,
            finalizado_em=timezone.now() - timedelta(hours=3),
        )
        self.rascunho.soft_delete()
        self._backfill()
        registro = AtividadeRegistro.all_objects.get(pk=self.rascunho.pk)
        self.assertEqual(
            registro.notificacao_enviada_em, registro.finalizado_em)

    # ─── B3 (§B): rascunho novo e legado reaberto ficam sem marcador ───

    def test_backfill_ignora_rascunho_inclusive_reaberto(self):
        """B3: só status='finalizado' é marcado; reaberto recebe e-mail depois."""
        legado = AtividadeRegistro.objects.create(
            projeto=self.projeto, componente=self.comp, atividade=self.atv,
            data_inicio='2026-02-01', data_final='2026-02-10',
            descricao=DESCRICAO_FINALIZAVEL, local='L', usuario=self.autor,
            email_organizacao='org@parceiro.org',
        )
        AtividadeRegistro.objects.filter(pk=legado.pk).update(
            status=AtividadeRegistro.STATUS_FINALIZADO,
            finalizado_em=timezone.now() - timedelta(hours=5),
        )
        legado.reabrir()
        self._backfill()
        rascunho = AtividadeRegistro.all_objects.get(pk=self.rascunho.pk)
        reaberto = AtividadeRegistro.all_objects.get(pk=legado.pk)
        self.assertIsNone(rascunho.notificacao_enviada_em)
        self.assertIsNone(reaberto.notificacao_enviada_em)

    # ─── B4 (C2): finalizado sem finalizado_em também é marcado ───

    def test_backfill_marca_finalizado_sem_data(self):
        """B4: Coalesce(finalizado_em, Now()) marca finalizado sem data."""
        AtividadeRegistro.objects.filter(pk=self.rascunho.pk).update(
            status=AtividadeRegistro.STATUS_FINALIZADO, finalizado_em=None)
        self._backfill()
        registro = AtividadeRegistro.all_objects.get(pk=self.rascunho.pk)
        self.assertIsNotNone(registro.notificacao_enviada_em)

    # ─── B5: marcador existente não é sobrescrito ───

    def test_backfill_nao_sobrescreve_marcador_existente(self):
        """B5: filtro notificacao_enviada_em__isnull=True torna o backfill idempotente."""
        valor_original = timezone.now() - timedelta(days=1)
        AtividadeRegistro.objects.filter(pk=self.rascunho.pk).update(
            status=AtividadeRegistro.STATUS_FINALIZADO,
            finalizado_em=timezone.now(),
            notificacao_enviada_em=valor_original,
        )
        self._backfill()
        registro = AtividadeRegistro.all_objects.get(pk=self.rascunho.pk)
        self.assertEqual(registro.notificacao_enviada_em, valor_original)
