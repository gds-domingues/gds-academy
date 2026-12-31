import uuid
from typing import ClassVar

from django.db import models


class Invite(models.Model):
    id = models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)
    cohort = models.ForeignKey("community.Cohort", on_delete=models.CASCADE)
    issuer = models.ForeignKey("accounts.Membership", on_delete=models.CASCADE)
    digest = models.CharField(max_length=64, unique=True)
    expires = models.DateTimeField()
    closed = models.BooleanField(default=False)


class Assignment(models.Model):
    id = models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)
    cohort = models.ForeignKey("community.Cohort", on_delete=models.CASCADE)
    edition = models.ForeignKey("catalog.Edition", on_delete=models.CASCADE)
    owner = models.ForeignKey("accounts.Membership", on_delete=models.CASCADE)
    due = models.DateField()

    class Meta:
        constraints: ClassVar[list] = [
            models.UniqueConstraint(fields=["cohort", "edition"], name="one_plan_for_class")
        ]
