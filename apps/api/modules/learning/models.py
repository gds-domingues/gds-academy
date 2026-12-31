from typing import ClassVar
from uuid import uuid4

from django.db import models


class Reading(models.Model):
    id = models.UUIDField(default=uuid4, primary_key=True, editable=False)
    enrollment = models.ForeignKey("catalog.Enrollment", on_delete=models.CASCADE)
    lesson = models.ForeignKey("content.Lesson", on_delete=models.PROTECT)
    position = models.PositiveSmallIntegerField(default=1)
    completed = models.BooleanField(default=False)
    revision = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints: ClassVar[list] = [
            models.UniqueConstraint(fields=["enrollment", "lesson"], name="reading_unique")
        ]


class Note(models.Model):
    id = models.UUIDField(default=uuid4, primary_key=True, editable=False)
    enrollment = models.ForeignKey("catalog.Enrollment", on_delete=models.CASCADE)
    lesson = models.ForeignKey("content.Lesson", on_delete=models.PROTECT)
    position = models.PositiveSmallIntegerField()
    text = models.TextField(max_length=4000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering: ClassVar[list] = ["-created_at", "-id"]
        indexes: ClassVar[list] = [
            models.Index(fields=["enrollment", "lesson", "-created_at"], name="notes_scope")
        ]
