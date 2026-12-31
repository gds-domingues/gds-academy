import uuid
from typing import ClassVar

from django.db import models


class LabRun(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enrollment = models.ForeignKey("catalog.Enrollment", on_delete=models.CASCADE)
    scenario = models.CharField(max_length=24)
    variant = models.CharField(max_length=12)
    version = models.PositiveSmallIntegerField(default=1)
    revision = models.PositiveIntegerField(default=0)
    choices = models.JSONField(default=list)
    score = models.PositiveSmallIntegerField(null=True)
    report = models.JSONField(default=dict)
    finished = models.DateTimeField(null=True)

    class Meta:
        constraints: ClassVar[list] = [
            models.UniqueConstraint(
                fields=["enrollment", "scenario", "variant"],
                condition=models.Q(finished__isnull=True),
                name="one_open_case",
            ),
            models.CheckConstraint(condition=models.Q(score__lte=100), name="lab_max_score"),
        ]
