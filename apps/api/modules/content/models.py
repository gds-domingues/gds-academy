"""Modelos de inventário de fontes, páginas, lições e imagens vinculadas."""

from __future__ import annotations

import uuid
from typing import ClassVar

from django.db import models
from django.db.models import Q

from modules.catalog.models import Chapter, Edition, Origin


class AssetKind(models.TextChoices):
    SYNTHETIC = "synthetic", "Sintético"
    PDF = "pdf", "PDF"
    IMAGE = "image", "Imagem"
    MARKDOWN = "markdown", "Markdown"
    OBSIDIAN = "obsidian", "Obsidian"
    CSV = "csv", "CSV"
    JSONL = "jsonl", "JSONL"
    DATABASE = "database", "Banco somente leitura"
    OTHER = "other", "Outro"


class AssetStatus(models.TextChoices):
    QUARANTINED = "quarantined", "Em quarentena"
    AVAILABLE = "available", "Disponível"
    BLOCKED = "blocked", "Bloqueado"


class RightsScope(models.TextChoices):
    ORIGINAL = "original", "Original sintético"
    LICENSED = "licensed", "Licenciado"
    PUBLIC_DOMAIN = "public_domain", "Domínio público"
    RESTRICTED = "restricted", "Restrito"


class Asset(models.Model):
    """Registro de inventário de um arquivo ou lote, com permissões separadas."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    edition = models.ForeignKey(
        Edition,
        on_delete=models.PROTECT,
        related_name="assets",
        verbose_name="edição",
    )
    external_id = models.CharField("identificador externo", max_length=80)
    title = models.CharField("título", max_length=200)
    kind = models.CharField(
        "tipo", max_length=16, choices=AssetKind.choices, default=AssetKind.OTHER
    )
    format = models.CharField("formato", max_length=80, blank=True)
    size_bytes = models.PositiveBigIntegerField("tamanho em bytes", default=0)
    sha256 = models.CharField("SHA-256", max_length=64, blank=True)
    storage_key = models.CharField("chave de armazenamento privado", max_length=255, blank=True)
    origin = models.CharField(
        "origem", max_length=16, choices=Origin.choices, default=Origin.PRODUCTION
    )
    status = models.CharField(
        "estado",
        max_length=16,
        choices=AssetStatus.choices,
        default=AssetStatus.QUARANTINED,
    )
    rights = models.CharField(
        "direitos", max_length=16, choices=RightsScope.choices, default=RightsScope.RESTRICTED
    )
    can_process = models.BooleanField("pode processar", default=False)
    can_adapt = models.BooleanField("pode adaptar", default=False)
    can_display = models.BooleanField("pode exibir", default=False)
    batch = models.CharField("lote", max_length=80, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "ativo de conteúdo"
        verbose_name_plural = "ativos de conteúdo"
        ordering: ClassVar[list[str]] = ["edition_id", "external_id", "id"]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["edition", "external_id"], name="content_asset_unique_external"
            ),
            models.CheckConstraint(
                condition=Q(origin__in=Origin.values), name="content_asset_origin_valid"
            ),
            models.CheckConstraint(
                condition=Q(status__in=AssetStatus.values), name="content_asset_status_valid"
            ),
            models.CheckConstraint(
                condition=Q(rights__in=RightsScope.values), name="content_asset_rights_valid"
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["edition", "origin", "status"], name="content_asset_scope_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.external_id} · {self.title}"


class AssetPage(models.Model):
    """Página física de um ativo, com rótulo impresso e seção de origem."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    asset = models.ForeignKey(
        Asset,
        on_delete=models.CASCADE,
        related_name="pages",
        verbose_name="ativo",
    )
    physical_index = models.PositiveIntegerField("posição física")
    printed_label = models.CharField("rótulo impresso", max_length=40, blank=True)
    section = models.CharField("seção", max_length=200, blank=True)
    chapter = models.ForeignKey(
        Chapter,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="asset_pages",
        verbose_name="capítulo",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "página do ativo"
        verbose_name_plural = "páginas do ativo"
        ordering: ClassVar[list[str]] = ["asset_id", "physical_index", "id"]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["asset", "physical_index"], name="content_page_unique_index"
            ),
            models.CheckConstraint(
                condition=Q(physical_index__gte=1), name="content_page_index_gte_1"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.asset_id} · página {self.physical_index}"


class Lesson(models.Model):
    """Lição ordenada de um capítulo, com origem editorial explícita."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    chapter = models.ForeignKey(
        Chapter,
        on_delete=models.PROTECT,
        related_name="lessons",
        verbose_name="capítulo",
    )
    position = models.PositiveSmallIntegerField("posição")
    slug = models.SlugField("identificador", max_length=120)
    title = models.CharField("título", max_length=200)
    summary = models.TextField("resumo", blank=True)
    estimated_minutes = models.PositiveSmallIntegerField("minutos estimados", default=10)
    origin = models.CharField(
        "origem", max_length=16, choices=Origin.choices, default=Origin.PRODUCTION
    )
    is_published = models.BooleanField("publicada", default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "lição"
        verbose_name_plural = "lições"
        ordering: ClassVar[list[str]] = ["chapter_id", "position", "id"]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["chapter", "position"], name="content_lesson_unique_position"
            ),
            models.UniqueConstraint(fields=["chapter", "slug"], name="content_lesson_unique_slug"),
            models.CheckConstraint(condition=Q(position__gte=1), name="content_lesson_position_ok"),
            models.CheckConstraint(
                condition=Q(estimated_minutes__gte=1), name="content_lesson_minutes_ok"
            ),
            models.CheckConstraint(
                condition=Q(origin__in=Origin.values), name="content_lesson_origin_valid"
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(
                fields=["chapter", "is_published", "position"], name="content_lesson_chapter_idx"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.position} · {self.title}"


class LessonSection(models.Model):
    """Seção de uma lição; âncoras e imagens apontam para ela sem alterar o texto."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        related_name="sections",
        verbose_name="lição",
    )
    position = models.PositiveSmallIntegerField("posição")
    anchor = models.SlugField("âncora", max_length=120)
    title = models.CharField("título", max_length=200)
    body = models.TextField("texto")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "seção da lição"
        verbose_name_plural = "seções da lição"
        ordering: ClassVar[list[str]] = ["lesson_id", "position", "id"]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["lesson", "position"], name="content_section_unique_position"
            ),
            models.UniqueConstraint(
                fields=["lesson", "anchor"], name="content_section_unique_anchor"
            ),
            models.CheckConstraint(
                condition=Q(position__gte=1), name="content_section_position_ok"
            ),
        ]

    def __str__(self) -> str:
        return f"{self.lesson_id} · {self.title}"


class LessonImage(models.Model):
    """Vínculo de imagem com lição, seção e página física do ativo de origem."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    lesson = models.ForeignKey(
        Lesson,
        on_delete=models.CASCADE,
        related_name="images",
        verbose_name="lição",
    )
    section = models.ForeignKey(
        LessonSection,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="images",
        verbose_name="seção",
    )
    asset = models.ForeignKey(
        Asset,
        on_delete=models.PROTECT,
        related_name="lesson_images",
        verbose_name="ativo",
    )
    page = models.ForeignKey(
        AssetPage,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="lesson_images",
        verbose_name="página do ativo",
    )
    position = models.PositiveSmallIntegerField("posição", default=1)
    alt_text = models.CharField("texto alternativo", max_length=300)
    caption = models.CharField("legenda", max_length=300, blank=True)
    origin = models.CharField(
        "origem", max_length=16, choices=Origin.choices, default=Origin.PRODUCTION
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "imagem da lição"
        verbose_name_plural = "imagens da lição"
        ordering: ClassVar[list[str]] = ["lesson_id", "position", "id"]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["lesson", "position"], name="content_image_unique_position"
            ),
            models.CheckConstraint(condition=Q(position__gte=1), name="content_image_position_ok"),
            models.CheckConstraint(
                condition=Q(origin__in=Origin.values), name="content_image_origin_valid"
            ),
        ]

    def __str__(self) -> str:
        return f"Imagem {self.position} · {self.lesson_id}"


class EditorialItem(models.Model):
    """Uma revisão submetida ao Studio, preservada após decisão e retirada."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    family = models.UUIDField(default=uuid.uuid4)
    revision = models.PositiveIntegerField(default=1)
    source = models.ForeignKey("imports.Record", on_delete=models.PROTECT)
    chapter = models.ForeignKey(Chapter, on_delete=models.PROTECT)
    objective = models.ForeignKey("catalog.Objective", on_delete=models.PROTECT)
    image = models.ForeignKey(
        "imports.Record", on_delete=models.PROTECT, related_name="+", null=True
    )
    author = models.ForeignKey("accounts.User", on_delete=models.PROTECT, related_name="+")
    kind = models.CharField(max_length=20)
    state = models.CharField(max_length=24, default="review")
    content = models.JSONField()
    reviewer = models.ForeignKey(
        "accounts.User", on_delete=models.PROTECT, related_name="+", null=True
    )
    ranking = models.JSONField(default=list)
    question = models.OneToOneField(
        "questions.QuestionVersion", on_delete=models.PROTECT, null=True
    )
    lesson = models.OneToOneField(
        Lesson, on_delete=models.PROTECT, null=True, related_name="editorial"
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints: ClassVar = [
            models.UniqueConstraint(fields=["family", "revision"], name="unique_item_revision")
        ]


class EditorialDecision(models.Model):
    item = models.ForeignKey(EditorialItem, on_delete=models.PROTECT, related_name="decisions")
    actor = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    action = models.CharField(max_length=32)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
