import uuid
from typing import ClassVar

from django.db import models


class Result(models.Model):
    attempt = models.OneToOneField(
        "attempts.Attempt", primary_key=True, on_delete=models.CASCADE, related_name="result"
    )
    earned = models.PositiveSmallIntegerField()
    possible = models.PositiveSmallIntegerField()
    perfect_count = models.PositiveSmallIntegerField()
    passed = models.BooleanField()
    next_chapter = models.ForeignKey("catalog.Chapter", null=True, on_delete=models.PROTECT)
    completed = models.BooleanField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints: ClassVar[list] = [
            models.CheckConstraint(
                condition=models.Q(
                    earned__lte=models.F("possible"), possible__gt=0, perfect_count__lte=20
                ),
                name="result_range",
            )
        ]


class Submission(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey("accounts.User", on_delete=models.CASCADE)
    organization = models.ForeignKey("accounts.Organization", on_delete=models.CASCADE)
    key_digest = models.CharField(max_length=64)
    confirmed = models.BooleanField()
    result = models.OneToOneField(Result, on_delete=models.CASCADE, related_name="submission")

    class Meta:
        constraints: ClassVar[list] = [
            models.UniqueConstraint(
                fields=["user", "organization", "key_digest"], name="submission_key_unique"
            )
        ]


class GradedEvent(models.Model):
    """Notificação transacional sem texto da questão, dados pessoais ou gabarito."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    result = models.OneToOneField(Result, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, db_index=True)
