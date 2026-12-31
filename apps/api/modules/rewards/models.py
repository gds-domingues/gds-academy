import uuid
from typing import ClassVar

from django.db import models


class Practice(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enrollment = models.ForeignKey("catalog.Enrollment", on_delete=models.CASCADE)
    mode = models.CharField(max_length=24)
    questions = models.JSONField()
    answers = models.JSONField(default=list)
    started_at = models.DateTimeField(auto_now_add=True)
    finished_at = models.DateTimeField(null=True)
    day = models.DateField(null=True)
    abandoned = models.BooleanField(default=False)

    class Meta:
        constraints: ClassVar[list] = [
            models.UniqueConstraint(
                fields=["enrollment"],
                condition=models.Q(finished_at__isnull=True),
                name="one_practice_per_enrollment",
            ),
        ]


class XPEvent(models.Model):
    """Crédito único por aluno, organização, origem e ação pedagógica."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE)
    organization = models.ForeignKey("accounts.Organization", on_delete=models.CASCADE)
    origin = models.CharField(max_length=16)
    result = models.ForeignKey(
        "grading.Result", on_delete=models.CASCADE, related_name="awards", null=True
    )
    reading = models.ForeignKey("learning.Reading", null=True, on_delete=models.CASCADE)
    practice = models.ForeignKey(Practice, null=True, on_delete=models.CASCADE)
    lab = models.ForeignKey("labs.LabRun", null=True, on_delete=models.CASCADE)
    rule = models.CharField(max_length=32)
    source = models.UUIDField()
    version = models.PositiveSmallIntegerField(default=1)
    delta = models.PositiveSmallIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints: ClassVar[list] = [
            models.UniqueConstraint(
                fields=["user", "organization", "origin", "rule", "source"],
                name="award_once_per_source",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(result__isnull=False, reading__isnull=True, practice__isnull=True)
                    | models.Q(result__isnull=True, reading__isnull=False, practice__isnull=True)
                    | models.Q(result__isnull=True, reading__isnull=True, practice__isnull=False)
                )
                & models.Q(lab__isnull=True)
                | models.Q(
                    lab__isnull=False,
                    practice__isnull=True,
                    reading__isnull=True,
                    result__isnull=True,
                ),
                name="xp_action_source",
            ),
            models.CheckConstraint(condition=models.Q(delta__gt=0), name="xp_positive"),
        ]
        indexes: ClassVar[list] = [
            models.Index(
                fields=["user", "organization", "origin", "-created_at"], name="xp_history"
            )
        ]


class Evidence(models.Model):
    """Uma observação por posição encerrada. O aluno e a edição vêm da matrícula."""

    item = models.OneToOneField("attempts.AttemptItem", on_delete=models.CASCADE, primary_key=True)
    credit = models.PositiveSmallIntegerField()
    confidence = models.PositiveSmallIntegerField(null=True)
    observed_at = models.DateTimeField(db_index=True)

    class Meta:
        constraints: ClassVar[list] = [
            models.CheckConstraint(
                condition=models.Q(credit__in=[0, 20, 50, 75, 100]), name="evidence_allowed_credit"
            )
        ]
