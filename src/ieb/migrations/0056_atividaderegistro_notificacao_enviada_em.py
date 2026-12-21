"""Issue #68: marcador de notificação de finalização + backfill dos já finalizados."""

from django.db import migrations, models
from django.db.models import F
from django.db.models.functions import Coalesce, Now


def marcar_finalizados_existentes(apps, schema_editor):
    """Marca como notificados todos os registros já finalizados.

    - _base_manager: inclui soft-deletados (o manager padrão do model filtra
      deleted_at; o modelo histórico de qualquer forma não tem esse manager).
    - Coalesce: finalizado sem finalizado_em (ex.: status mudado pelo admin)
      também é marcado, com o horário da migração.
    - notificacao_enviada_em__isnull=True: idempotente, não sobrescreve.
    A query roda só aqui, nunca no carregamento do módulo.

    Política para legados já reabertos (§B): reabrir() apaga finalizado_em, e
    um registro reaberto antes do deploy é indistinguível de um rascunho — o
    backfill não o marca, e ele recebe 1 e-mail na próxima finalização. Aceito
    e documentado (não há histórico no repo para identificar esses registros).
    """
    AtividadeRegistro = apps.get_model('ieb', 'AtividadeRegistro')
    AtividadeRegistro._base_manager.filter(
        status='finalizado',
        notificacao_enviada_em__isnull=True,
    ).update(notificacao_enviada_em=Coalesce(F('finalizado_em'), Now()))


class Migration(migrations.Migration):

    dependencies = [
        ('ieb', '0055_d12_d13_populate_regiao'),
    ]

    operations = [
        migrations.AddField(
            model_name='atividaderegistro',
            name='notificacao_enviada_em',
            field=models.DateTimeField(
                blank=True, null=True,
                verbose_name='Notificação de finalização enviada em',
            ),
        ),
        migrations.RunPython(
            marcar_finalizados_existentes,
            reverse_code=migrations.RunPython.noop,
        ),
    ]
