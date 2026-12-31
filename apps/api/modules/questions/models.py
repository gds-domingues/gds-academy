"""Famílias de decisão, versões imutáveis, alternativas e decisões de revisão."""

from __future__ import annotations

import uuid
from typing import ClassVar

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone

from modules.catalog.models import Chapter, Edition, Objective, Origin


class QuestionState(models.TextChoices):
    DRAFT = "draft", "Rascunho"
    IN_REVIEW = "in_review", "Em revisão"
    APPROVED = "approved", "Aprovada"
    PUBLISHED = "published", "Publicada"
    RETIRED = "retired", "Retirada"


class Difficulty(models.TextChoices):
    EASY = "easy", "Fácil"
    MEDIUM = "medium", "Intermediária"
    HARD = "hard", "Difícil"
    ADVANCED = "advanced", "Avançada"
    CHALLENGE = "challenge", "Desafio"


class QuestionKind(models.TextChoices):
    DECISION = "decision", "Decisão com cinco alternativas"


class ReviewOutcome(models.TextChoices):
    APPROVED = "approved", "Aprovada"
    CHANGES_REQUESTED = "changes_requested", "Correções solicitadas"
    REJECTED = "rejected", "Rejeitada"


ALLOWED_SCORES: tuple[int, ...] = (0, 20, 50, 75, 100)


class QuestionFamily(models.Model):
    """Agrupador estável de uma decisão; variantes e traduções ficam na mesma família."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    chapter = models.ForeignKey(
        Chapter,
        on_delete=models.PROTECT,
        related_name="question_families",
        verbose_name="capítulo",
    )
    code = models.CharField("código da família", max_length=80)
    origin = models.CharField(
        "origem", max_length=16, choices=Origin.choices, default=Origin.PRODUCTION
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "família de questão"
        verbose_name_plural = "famílias de questão"
        ordering: ClassVar[list[str]] = ["chapter_id", "code", "id"]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["chapter", "code"], name="qfamily_unique_chapter_code"),
            models.CheckConstraint(
                condition=Q(origin__in=Origin.values), name="qfamily_origin_valid"
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["chapter", "origin"], name="qfamily_chapter_origin_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.code} · {self.chapter_id}"


class QuestionVersion(models.Model):
    """Versão editorial imutável de uma família, com rubrica privada de cinco pesos."""

    IDENTITY_FIELDS: ClassVar[tuple[str, ...]] = (
        "family_id",
        "edition_id",
        "external_id",
        "version",
        "language",
        "origin",
    )
    CONTENT_FIELDS: ClassVar[tuple[str, ...]] = (
        "kind",
        "difficulty",
        "objective_id",
        "stem",
        "explanation",
        "source_asset_id",
        "source_page_index",
        "source_page_label",
        "source_section",
        "batch",
        "tags",
        "author_id",
    )
    ALLOWED_TRANSITIONS: ClassVar[dict[str, frozenset[str]]] = {
        QuestionState.DRAFT: frozenset({QuestionState.IN_REVIEW, QuestionState.RETIRED}),
        QuestionState.IN_REVIEW: frozenset(
            {QuestionState.DRAFT, QuestionState.APPROVED, QuestionState.RETIRED}
        ),
        QuestionState.APPROVED: frozenset({QuestionState.PUBLISHED, QuestionState.RETIRED}),
        QuestionState.PUBLISHED: frozenset({QuestionState.RETIRED}),
        QuestionState.RETIRED: frozenset(),
    }

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    family = models.ForeignKey(
        QuestionFamily,
        on_delete=models.PROTECT,
        related_name="versions",
        verbose_name="família",
    )
    edition = models.ForeignKey(
        Edition,
        on_delete=models.PROTECT,
        related_name="question_versions",
        verbose_name="edição",
    )
    external_id = models.CharField("identificador externo", max_length=120)
    version = models.PositiveSmallIntegerField("versão", default=1)
    language = models.CharField("idioma", max_length=10, default="pt-BR")
    state = models.CharField(
        "estado", max_length=16, choices=QuestionState.choices, default=QuestionState.DRAFT
    )
    kind = models.CharField(
        "formato", max_length=16, choices=QuestionKind.choices, default=QuestionKind.DECISION
    )
    difficulty = models.CharField("dificuldade", max_length=16, choices=Difficulty.choices)
    objective = models.ForeignKey(
        Objective,
        on_delete=models.PROTECT,
        related_name="question_versions",
        verbose_name="objetivo primário",
    )
    stem = models.TextField("enunciado")
    explanation = models.TextField("explicação privada")
    source_asset = models.ForeignKey(
        "content.Asset",
        on_delete=models.PROTECT,
        related_name="question_versions",
        verbose_name="ativo de origem",
    )
    source_page_index = models.PositiveIntegerField("página de origem", null=True, blank=True)
    source_page_label = models.CharField("rótulo impresso", max_length=40, blank=True)
    source_section = models.CharField("seção de origem", max_length=200, blank=True)
    origin = models.CharField(
        "origem", max_length=16, choices=Origin.choices, default=Origin.PRODUCTION
    )
    batch = models.CharField("lote", max_length=80, blank=True)
    tags = models.JSONField("etiquetas", default=list, blank=True)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="authored_question_versions",
        verbose_name="autor",
    )
    approved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="approved_question_versions",
        verbose_name="revisor que aprovou",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "versão de questão"
        verbose_name_plural = "versões de questão"
        ordering: ClassVar[list[str]] = ["family_id", "version", "language", "id"]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(
                fields=["edition", "external_id", "version"],
                name="qversion_unique_external_version",
            ),
            models.UniqueConstraint(
                fields=["family", "edition", "version", "language"],
                name="qversion_unique_family_version",
            ),
            models.CheckConstraint(condition=Q(version__gte=1), name="qversion_version_gte_1"),
            models.CheckConstraint(
                condition=Q(state__in=QuestionState.values), name="qversion_state_valid"
            ),
            models.CheckConstraint(
                condition=Q(kind__in=QuestionKind.values), name="qversion_kind_valid"
            ),
            models.CheckConstraint(
                condition=Q(difficulty__in=Difficulty.values), name="qversion_difficulty_valid"
            ),
            models.CheckConstraint(
                condition=Q(origin__in=Origin.values), name="qversion_origin_valid"
            ),
            models.CheckConstraint(
                condition=Q(source_page_index__isnull=True) | Q(source_page_index__gte=1),
                name="qversion_source_page_gte_1",
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["edition", "state"], name="qver_edition_state_idx"),
            models.Index(fields=["family", "state"], name="qver_family_state_idx"),
            models.Index(fields=["objective", "state"], name="qver_objective_state_idx"),
            models.Index(fields=["edition", "language"], name="qver_edition_lang_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.external_id} v{self.version} · {self.state}"

    def _validate_origin_consistency(self) -> None:
        family = self.family
        edition = self.edition
        if self.edition_id != family.chapter.edition_id:
            raise ValidationError("A edição da versão deve ser a edição do capítulo da família.")
        if self.origin != family.origin or self.origin != edition.book.origin:
            raise ValidationError("Família, versão e livro devem ter a mesma origem editorial.")

    def save(self, *args: object, **kwargs: object) -> None:
        self._validate_origin_consistency()
        if self._state.adding:
            if self.state != QuestionState.DRAFT:
                raise ValidationError("Toda versão começa em rascunho.")
            if self.published_at is not None:
                raise ValidationError("Versão em rascunho não pode ter data de publicação.")
            super().save(*args, **kwargs)
            return

        stored = type(self).objects.get(pk=self.pk)
        for field in self.IDENTITY_FIELDS:
            if getattr(self, field) != getattr(stored, field):
                raise ValidationError(
                    {"identity": ["Identidade da versão é imutável; crie outra versão."]}
                )
        if stored.state != QuestionState.DRAFT:
            changed = [
                field
                for field in self.CONTENT_FIELDS
                if getattr(self, field) != getattr(stored, field)
            ]
            if changed:
                raise ValidationError(
                    {"content": ["Versão fora de rascunho é imutável; crie outra versão."]}
                )
        if self.state != stored.state:
            allowed = self.ALLOWED_TRANSITIONS.get(stored.state, frozenset())
            if self.state not in allowed:
                raise ValidationError(
                    {"state": [f"Transição inválida de {stored.state} para {self.state}."]}
                )
        if self.state == QuestionState.PUBLISHED and self.published_at is None:
            self.published_at = timezone.now()
        super().save(*args, **kwargs)

    def delete(self, *args: object, **kwargs: object) -> tuple[int, dict[str, int]]:
        if self.state != QuestionState.DRAFT:
            raise ValidationError("Versões fora de rascunho não podem ser apagadas; retire-as.")
        return super().delete(*args, **kwargs)


class QuestionChoice(models.Model):
    """Alternativa de decisão com pontuação inteira e justificativa privada."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    version = models.ForeignKey(
        QuestionVersion,
        on_delete=models.CASCADE,
        related_name="choices",
        verbose_name="versão",
    )
    opaque_id = models.CharField("identificador estável", max_length=16)
    text = models.TextField("texto")
    score = models.PositiveSmallIntegerField("pontuação")
    rationale = models.TextField("justificativa")
    position = models.PositiveSmallIntegerField("posição canônica", default=1)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "alternativa"
        verbose_name_plural = "alternativas"
        ordering: ClassVar[list[str]] = ["version_id", "position", "id"]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.UniqueConstraint(fields=["version", "opaque_id"], name="qchoice_unique_token"),
            models.UniqueConstraint(fields=["version", "position"], name="qchoice_unique_position"),
            models.UniqueConstraint(fields=["version", "score"], name="qchoice_unique_score"),
            models.CheckConstraint(
                condition=Q(score__in=ALLOWED_SCORES), name="qchoice_score_allowed"
            ),
            models.CheckConstraint(
                condition=Q(position__gte=1) & Q(position__lte=5), name="qchoice_position_range"
            ),
            models.CheckConstraint(condition=~Q(opaque_id=""), name="qchoice_token_nonempty"),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["version", "position"], name="qchoice_version_pos_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.opaque_id} · {self.score}"

    def _version_state(self) -> str:
        current = (
            QuestionVersion.objects.filter(pk=self.version_id)
            .values_list("state", flat=True)
            .first()
        )
        return str(current or "")

    def save(self, *args: object, **kwargs: object) -> None:
        state = self._version_state()
        if self._state.adding:
            if state != QuestionState.DRAFT:
                raise ValidationError("Alternativas só podem ser criadas em versão de rascunho.")
        else:
            stored = type(self).objects.get(pk=self.pk)
            changed = any(
                getattr(self, field) != getattr(stored, field)
                for field in ("version_id", "opaque_id", "text", "score", "rationale", "position")
            )
            if changed and state != QuestionState.DRAFT:
                raise ValidationError("Alternativa de versão fora de rascunho é imutável.")
        super().save(*args, **kwargs)

    def delete(self, *args: object, **kwargs: object) -> tuple[int, dict[str, int]]:
        if self._version_state() != QuestionState.DRAFT:
            raise ValidationError("Alternativas fora de rascunho não podem ser apagadas.")
        return super().delete(*args, **kwargs)


class QuestionReview(models.Model):
    """Parecer editorial registrado; histórico preservado fora do rascunho."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    version = models.ForeignKey(
        QuestionVersion,
        on_delete=models.PROTECT,
        related_name="reviews",
        verbose_name="versão",
    )
    reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="question_reviews",
        verbose_name="revisor",
    )
    outcome = models.CharField("parecer", max_length=20, choices=ReviewOutcome.choices)
    note = models.TextField("observação", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "parecer de questão"
        verbose_name_plural = "pareceres de questão"
        ordering: ClassVar[list[str]] = ["version_id", "-created_at", "id"]
        constraints: ClassVar[list[models.BaseConstraint]] = [
            models.CheckConstraint(
                condition=Q(outcome__in=ReviewOutcome.values), name="qreview_outcome_valid"
            ),
        ]
        indexes: ClassVar[list[models.Index]] = [
            models.Index(fields=["version", "created_at"], name="qreview_version_created_idx"),
        ]

    def __str__(self) -> str:
        return f"{self.version_id} · {self.outcome}"
