import uuid
from typing import ClassVar

from django.db import models
from django.db.models import Q


class Attempt(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enrollment = models.ForeignKey(
        "catalog.Enrollment", on_delete=models.CASCADE, related_name="attempts"
    )
    chapter = models.ForeignKey("catalog.Chapter", on_delete=models.PROTECT)
    mode = models.CharField(max_length=24, default="chapter")
    status = models.CharField(max_length=20, default="in_progress")
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True)
    retry_of = models.OneToOneField(
        "self", on_delete=models.SET_NULL, null=True, related_name="retry"
    )
    policy = models.JSONField()
    selection = models.JSONField()

    class Meta:
        constraints: ClassVar[list] = [
            models.UniqueConstraint(
                fields=["enrollment", "chapter", "mode"],
                condition=Q(status="in_progress"),
                name="attempt_active_unique",
            ),
            models.CheckConstraint(
                condition=Q(status__in=["in_progress", "submitted", "graded"]),
                name="attempt_state_valid",
            ),
        ]
        indexes: ClassVar[list] = [
            models.Index(fields=["enrollment", "chapter", "-started_at"], name="attempt_history")
        ]


class AttemptItem(models.Model):
    """O vínculo com matrícula e o proprietário é sempre o da tentativa."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    attempt = models.ForeignKey(Attempt, related_name="items", on_delete=models.CASCADE)
    slot = models.PositiveSmallIntegerField()
    family = models.ForeignKey("questions.QuestionFamily", on_delete=models.PROTECT)
    version = models.ForeignKey("questions.QuestionVersion", on_delete=models.PROTECT)
    # Lista de pares, preserva a ordem inclusive em jsonb.
    options = models.JSONField()
    selected = models.UUIDField(null=True)
    confidence = models.PositiveSmallIntegerField(null=True)
    flagged = models.BooleanField(default=False)
    revision = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering: ClassVar[list] = ["slot"]
        constraints: ClassVar[list] = [
            models.UniqueConstraint(fields=["attempt", "slot"], name="attempt_slot_unique"),
            models.UniqueConstraint(fields=["attempt", "family"], name="attempt_family_unique"),
            models.CheckConstraint(condition=Q(slot__range=(1, 20)), name="attempt_slot_range"),
            models.CheckConstraint(
                condition=Q(confidence__isnull=True) | Q(confidence__range=(0, 100)),
                name="attempt_confidence_range",
            ),
        ]

    def choices(self):
        return {str(c.pk): c for c in self.version.choices.all()}

    def answer(self):
        if self.selected is None:
            return None
        return self.choices()[dict(self.options)[str(self.selected)]]


class PoolAlert(models.Model):
    chapter = models.OneToOneField("catalog.Chapter", on_delete=models.CASCADE)
    eligible = models.PositiveIntegerField()
    updated_at = models.DateTimeField(auto_now=True)
