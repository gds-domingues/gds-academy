"""Modelos de catálogo, origem editorial, matrícula e desbloqueio de capítulos."""

from __future__ import annotations

import uuid
from typing import ClassVar

from django.conf import settings
from django.db import models
from django.db.models import Q


class Origin(models.TextChoices):
    PRODUCTION = "production", "Produção"
    DEMO = "demo", "Demonstração"


class Course(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    slug = models.SlugField("identificador", max_length=80, unique=True)
    title = models.CharField("título", max_length=200)
    description = models.TextField("descrição", blank=True)
    origin = models.CharField(
        "origem", max_length=16, choices=Origin.choices, default=Origin.PRODUCTION
    )
    is_published = models.BooleanField("publicado", default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "curso"
        verbose_name_plural = "cursos"
        ordering: ClassVar[list[str]] = ["title", "id"]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=Q(origin__in=Origin.values),
                name="catalog_course_origin_valid",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["origin", "is_published"], name="catalog_course_vis_idx"),
        ]

    def __str__(self) -> str:
        return self.title


class Book(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    slug = models.SlugField("identificador", max_length=80, unique=True)
    title = models.CharField("título", max_length=200)
    subtitle = models.CharField("subtítulo", max_length=200, blank=True)
    description = models.TextField("descrição", blank=True)
    origin = models.CharField(
        "origem", max_length=16, choices=Origin.choices, default=Origin.PRODUCTION
    )
    is_published = models.BooleanField("publicado", default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "livro"
        verbose_name_plural = "livros"
        ordering: ClassVar[list[str]] = ["title", "id"]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=Q(origin__in=Origin.values),
                name="catalog_book_origin_valid",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["origin", "is_published"], name="catalog_book_vis_idx"),
        ]

    def __str__(self) -> str:
        return self.title


class Edition(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    book = models.ForeignKey(
        Book,
        on_delete=models.PROTECT,
        related_name="editions",
        verbose_name="livro",
    )
    version = models.PositiveSmallIntegerField("versão", default=1)
    language = models.CharField("idioma", max_length=10, default="pt-BR")
    title = models.CharField("título da edição", max_length=200, blank=True)
    is_published = models.BooleanField("publicada", default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "edição"
        verbose_name_plural = "edições"
        ordering: ClassVar[list[str]] = ["book_id", "version", "language", "id"]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["book", "version", "language"],
                name="catalog_edition_unique_version_lang",
            ),
            models.CheckConstraint(
                condition=Q(version__gte=1),
                name="catalog_edition_version_gte_1",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["book", "is_published"], name="catalog_edition_book_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.book.title} · v{self.version} · {self.language}"


class CourseEdition(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name="course_editions",
        verbose_name="curso",
    )
    edition = models.ForeignKey(
        Edition,
        on_delete=models.CASCADE,
        related_name="course_editions",
        verbose_name="edição",
    )
    position = models.PositiveSmallIntegerField("posição", default=1)

    class Meta:
        verbose_name = "edição do curso"
        verbose_name_plural = "edições do curso"
        ordering: ClassVar[list[str]] = ["course_id", "position", "id"]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["course", "edition"],
                name="catalog_courseed_unique_edition",
            ),
            models.UniqueConstraint(
                fields=["course", "position"],
                name="catalog_courseed_unique_position",
            ),
            models.CheckConstraint(
                condition=Q(position__gte=1),
                name="catalog_courseed_position_gte_1",
            ),
        ]


class Chapter(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    edition = models.ForeignKey(
        Edition,
        on_delete=models.PROTECT,
        related_name="chapters",
        verbose_name="edição",
    )
    position = models.PositiveSmallIntegerField("posição")
    title = models.CharField("título", max_length=200)
    summary = models.TextField("resumo", blank=True)
    is_published = models.BooleanField("publicado", default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "capítulo"
        verbose_name_plural = "capítulos"
        ordering: ClassVar[list[str]] = ["edition_id", "position", "id"]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["edition", "position"],
                name="catalog_chapter_unique_position",
            ),
            models.CheckConstraint(
                condition=Q(position__gte=1),
                name="catalog_chapter_position_gte_1",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(
                fields=["edition", "is_published", "position"],
                name="catalog_chapter_edition_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.position} · {self.title}"


class Objective(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField("código", max_length=40, unique=True)
    title = models.CharField("título", max_length=200)
    description = models.TextField("descrição", blank=True)
    origin = models.CharField(
        "origem", max_length=16, choices=Origin.choices, default=Origin.PRODUCTION
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "objetivo"
        verbose_name_plural = "objetivos"
        ordering: ClassVar[list[str]] = ["code", "id"]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=Q(origin__in=Origin.values),
                name="catalog_objective_origin_valid",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["origin", "code"], name="catalog_objective_origin_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.code} · {self.title}"


class ChapterObjective(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    chapter = models.ForeignKey(
        Chapter,
        on_delete=models.CASCADE,
        related_name="chapter_objectives",
        verbose_name="capítulo",
    )
    objective = models.ForeignKey(
        Objective,
        on_delete=models.PROTECT,
        related_name="chapter_objectives",
        verbose_name="objetivo",
    )
    position = models.PositiveSmallIntegerField("posição", default=1)

    class Meta:
        verbose_name = "objetivo do capítulo"
        verbose_name_plural = "objetivos do capítulo"
        ordering: ClassVar[list[str]] = ["chapter_id", "position", "id"]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["chapter", "objective"],
                name="catalog_chobj_unique_objective",
            ),
            models.UniqueConstraint(
                fields=["chapter", "position"],
                name="catalog_chobj_unique_position",
            ),
            models.CheckConstraint(
                condition=Q(position__gte=1),
                name="catalog_chobj_position_gte_1",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["objective"], name="catalog_chobj_objective_idx"),
        ]


class Enrollment(models.Model):
    """Matrícula explícita e única por conta e edição, no escopo da organização."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(
        "accounts.Organization",
        on_delete=models.CASCADE,
        related_name="enrollments",
        verbose_name="organização",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="enrollments",
        verbose_name="usuário",
    )
    edition = models.ForeignKey(
        Edition,
        on_delete=models.PROTECT,
        related_name="enrollments",
        verbose_name="edição",
    )
    is_active = models.BooleanField("ativa", default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "matrícula"
        verbose_name_plural = "matrículas"
        ordering: ClassVar[list[str]] = ["-created_at", "id"]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["organization", "user", "edition"],
                condition=Q(is_active=True),
                name="catalog_enrollment_unique_active",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(
                fields=["organization", "user", "is_active"],
                name="catalog_enroll_org_user_idx",
            ),
            models.Index(
                fields=["edition", "is_active"],
                name="catalog_enroll_edition_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"Matrícula {self.user_id} · {self.edition_id}"


class ChapterUnlock(models.Model):
    """Desbloqueio explícito do próximo capítulo após aprovação anterior."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey(
        "accounts.Organization",
        on_delete=models.CASCADE,
        related_name="chapter_unlocks",
        verbose_name="organização",
    )
    enrollment = models.ForeignKey(
        Enrollment,
        on_delete=models.CASCADE,
        related_name="unlocks",
        verbose_name="matrícula",
    )
    chapter = models.ForeignKey(
        Chapter,
        on_delete=models.CASCADE,
        related_name="unlocks",
        verbose_name="capítulo",
    )
    unlocked_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "desbloqueio"
        verbose_name_plural = "desbloqueios"
        ordering: ClassVar[list[str]] = ["enrollment_id", "chapter_id"]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["enrollment", "chapter"],
                name="catalog_unlock_unique_chapter",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(
                fields=["organization", "enrollment"],
                name="catalog_unlock_org_enroll_idx",
            ),
        ]

    def __str__(self) -> str:
        return f"Desbloqueio {self.enrollment_id} · {self.chapter_id}"
