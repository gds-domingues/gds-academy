import uuid
from typing import ClassVar

from django.db import models


class ChapterProgress(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    enrollment = models.ForeignKey(
        "catalog.Enrollment", on_delete=models.CASCADE, related_name="chapter_progress"
    )
    chapter = models.ForeignKey("catalog.Chapter", on_delete=models.PROTECT)
    best_earned = models.PositiveSmallIntegerField(default=0)
    attempts = models.PositiveIntegerField(default=0)
    passed_at = models.DateTimeField(null=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints: ClassVar[list] = [
            models.UniqueConstraint(
                fields=["enrollment", "chapter"], name="chapter_progress_unique"
            ),
            models.CheckConstraint(
                condition=models.Q(best_earned__lte=2000), name="progress_earned_limit"
            ),
        ]


class CourseCompletion(models.Model):
    enrollment = models.OneToOneField(
        "catalog.Enrollment", primary_key=True, on_delete=models.CASCADE
    )
    completed_at = models.DateTimeField(auto_now_add=True)
