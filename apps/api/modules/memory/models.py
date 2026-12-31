import uuid
from typing import ClassVar

from django.db import models


class Schedule(models.Model):
    membership = models.OneToOneField("accounts.Membership", on_delete=models.CASCADE)
    zone = models.CharField(max_length=64, default="America/Sao_Paulo")
    minutes = models.PositiveSmallIntegerField(default=15)
    rest = models.JSONField(default=list)
    target = models.DateField(null=True)
    focus = models.BooleanField(default=False)


class CardNote(models.Model):
    evidence = models.OneToOneField("rewards.Evidence", on_delete=models.CASCADE)
    cause = models.CharField(max_length=500)


class Recall(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    evidence = models.ForeignKey(
        "rewards.Evidence", on_delete=models.CASCADE, related_name="recalls"
    )
    revision = models.PositiveIntegerField()
    rating = models.CharField(max_length=16)
    selected = models.UUIDField()
    credit = models.PositiveSmallIntegerField()
    stage = models.PositiveSmallIntegerField()
    due = models.DateField()
    day = models.DateField()
    reviewed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering: ClassVar[list] = ["revision"]
        constraints: ClassVar[list] = [
            models.UniqueConstraint(fields=["evidence", "revision"], name="recall_once"),
            models.UniqueConstraint(fields=["evidence", "day"], name="recall_day"),
        ]


class Pause(models.Model):
    schedule = models.ForeignKey(Schedule, on_delete=models.CASCADE)
    source = models.CharField(max_length=120)
    resume = models.DateField(null=True)

    class Meta:
        constraints: ClassVar[list] = [
            models.UniqueConstraint(fields=["schedule", "source"], name="pause_once")
        ]
