from typing import ClassVar
from uuid import uuid4

from django.db import models


class Simulation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    enrollment = models.ForeignKey("catalog.Enrollment", on_delete=models.CASCADE)
    started = models.DateTimeField()
    deadline = models.DateTimeField(db_index=True)
    finished = models.DateTimeField(null=True)
    policy = models.JSONField()
    questions = models.JSONField()
    answers = models.JSONField(default=dict)
    result = models.JSONField(null=True)
    revision = models.PositiveIntegerField(default=0)

    class Meta:
        constraints: ClassVar[list] = [
            models.UniqueConstraint(
                fields=["enrollment"],
                condition=models.Q(finished__isnull=True),
                name="one_active_simulation",
            ),
        ]
