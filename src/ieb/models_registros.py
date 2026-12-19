from django.db import models, transaction
from django.conf import settings
from django.utils import timezone
from PIL import Image
import os
import logging

from .models_projetos import (
    Projeto, Componente, Atividade, Subatividade, EquipeProjeto,
)

logger = logging.getLogger(__name__)


class AtividadeRegistroAtivoManager(models.Manager):
    """Manager padrão: exclui registros com `deleted_at` preenchido."""

    def get_queryset(self):
        return super().get_queryset().filter(deleted_at__isnull=True)


class AtividadeRegistro(models.Model):
    STATUS_RASCUNHO = 'rascunho'
    STATUS_FINALIZADO = 'finalizado'
    STATUS_CHOICES = [
        (STATUS_RASCUNHO, 'Rascunho'),
        (STATUS_FINALIZADO, 'Finalizado'),
    ]

    projeto = models.ForeignKey(Projeto, on_delete=models.CASCADE)
    # A1 v2 (2026-06-10): componente e atividade opcionais no rascunho.
    # Projeto continua obrigatório (decisão 9.4 do questionário).
    componente = models.ForeignKey(Componente, on_delete=models.CASCADE, null=True, blank=True)
    atividade = models.ForeignKey(Atividade, on_delete=models.CASCADE, null=True, blank=True)
    subatividade = models.ForeignKey(Subatividade, on_delete=models.SET_NULL, null=True, blank=True)
    # D06: texto livre quando subatividade seleciona "Outros" — não cria FK
    subatividade_outro = models.CharField(
        max_length=255, blank=True,
        verbose_name='Outra subatividade',
        help_text='Preencha se a subatividade não estiver listada acima',
    )
    equipe_projeto = models.ForeignKey(EquipeProjeto, on_delete=models.CASCADE, null=True, blank=True)
    equipe_adicional = models.ManyToManyField(EquipeProjeto, related_name='atividades_registradas', blank=True)
    data_inicio = models.DateField(null=True, blank=True)
    data_final = models.DateField(null=True, blank=True)
    desafios = models.CharField(max_length=255, blank=True)
    propostas = models.CharField(max_length=255, blank=True)
    sucesso = models.CharField(max_length=255, blank=True)
    melhores_praticas = models.CharField(max_length=255, blank=True)
    descricao = models.TextField(blank=True)  # A1 v2: rascunho pode ter descrição vazia
    local = models.CharField(max_length=255, blank=True)  # A1 v2: rascunho pode ter local vazio
    # D08: indica que não houve controle sobre a lista de presença
    sem_controle_lista = models.BooleanField(
        default=False,
        verbose_name='Atividade sem controle de lista de presença',
        help_text='Marque se não houve lista de presença nesta atividade',
    )
    comentarios = models.TextField(blank=True)
    email_organizacao = models.EmailField(max_length=255, blank=True, null=True)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='atividades_registradas_criadas',
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_RASCUNHO,
        db_index=True,
    )
    finalizado_em = models.DateTimeField(null=True, blank=True)
    # Issue #68: marca o envio da notificação de finalização. Não é zerado em
    # reabrir() — garante no máximo um envio bem-sucedido por registro.
    notificacao_enviada_em = models.DateTimeField(
        null=True, blank=True,
        verbose_name='Notificação de finalização enviada em',
    )
    deleted_at = models.DateTimeField(null=True, blank=True, db_index=True)

    objects = AtividadeRegistroAtivoManager()
    all_objects = models.Manager()

    # A1 v2 (2026-06-10): removida CheckConstraint data_final >= data_inicio.
    # Rascunho aceita datas invertidas (decisão 2.4). Validação no
    # finalizar fica em AtividadeRegistroForm.clean().

    def __str__(self):
        parts = []
        if self.data_inicio:
            parts.append(str(self.data_inicio))
        if self.projeto:
            parts.append(self.projeto.nome)
        if self.componente:
            parts.append(f"COMP-{self.componente.codigo}")
        if self.atividade:
            parts.append(f"ATIV-{self.atividade.codigo} - {self.atividade.nome}")
        return " / ".join(parts) if parts else f"AtividadeRegistro #{self.pk or '?'}"

    @property
    def is_rascunho(self):
        return self.status == self.STATUS_RASCUNHO

    @property
    def is_finalizado(self):
        return self.status == self.STATUS_FINALIZADO

    @property
    def is_deleted(self):
        return self.deleted_at is not None

    def finalizar(self):
        """Finaliza e agenda a notificação para depois do commit (Issue #68).

        Regra única para form, rota dedicada e edição. Rollback descarta o
        callback; a idempotência fica em notificar_finalizacao().
        """
        self.status = self.STATUS_FINALIZADO
        self.finalizado_em = timezone.now()
        self.save(update_fields=['status', 'finalizado_em'])
        registro_id = self.pk
        transaction.on_commit(
            lambda: _notificar_finalizacao(registro_id), robust=True,
        )

    def reabrir(self):
        """Reabre como rascunho.

        Não zera `notificacao_enviada_em` (Issue #68, §B do plano: reabrir +
        finalizar de novo não reenvia uma notificação já enviada com sucesso).
        """
        self.status = self.STATUS_RASCUNHO
        self.finalizado_em = None
        self.save(update_fields=['status', 'finalizado_em'])

    def soft_delete(self):
        self.deleted_at = timezone.now()
        self.save(update_fields=['deleted_at'])

    def restore(self):
        self.deleted_at = None
        self.save(update_fields=['deleted_at'])


def _notificar_finalizacao(registro_id):
    # Import tardio: helpers_notificacao importa ..models (evita ciclo no load).
    from .views.helpers_notificacao import notificar_finalizacao
    notificar_finalizacao(registro_id)


class AtividadeRegistroFoto(models.Model):
    atividade_registro = models.ForeignKey(AtividadeRegistro, on_delete=models.CASCADE, related_name='fotos_set')
    foto = models.ImageField(upload_to='fotos/', max_length=255)
    foto_thumbnail = models.ImageField(upload_to='fotos/thumbnails/', blank=True, editable=False, max_length=255)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.foto:
            try:
                img_path = self.foto.path
                with Image.open(img_path) as img:
                    if img.mode == 'RGBA':
                        img = img.convert('RGB')
                    img.thumbnail((300, 300))
                    thumbnail_dir = os.path.join(os.path.dirname(img_path), 'thumbnails')
                    if not os.path.exists(thumbnail_dir):
                        os.makedirs(thumbnail_dir)
                    thumbnail_path = os.path.join(thumbnail_dir, os.path.basename(img_path))
                    img.save(thumbnail_path, format='JPEG', quality=85)
                    self.foto_thumbnail.name = os.path.join('fotos/thumbnails/', os.path.basename(img_path))
                    # Use update_fields para evitar loop infinito (save chama save)
                    type(self).objects.filter(pk=self.pk).update(foto_thumbnail=self.foto_thumbnail)
            except Exception:
                logger.exception(
                    'Erro ao gerar thumbnail para AtividadeRegistroFoto pk=%s (foto=%s)',
                    self.pk, getattr(self.foto, 'name', '?'),
                )
    def __str__(self):
        return f"Foto - {self.atividade_registro}"


class AtividadeRegistroListaPresenca(models.Model):
    atividade_registro = models.ForeignKey(AtividadeRegistro, on_delete=models.CASCADE, related_name='listas_presenca_set')
    arquivo = models.FileField(upload_to='listas_presenca/', max_length=255)

    def __str__(self):
        return f"Lista de presença - {self.atividade_registro}"


# GESTÃO DE PROJETOS

# CATÁLOGOS GEOGRÁFICOS
