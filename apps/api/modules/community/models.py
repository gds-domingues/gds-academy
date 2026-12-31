import uuid
from typing import ClassVar

from django.db import models


class Cohort(models.Model):
    id = models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)
    organization = models.ForeignKey("accounts.Organization", on_delete=models.CASCADE)
    name = models.CharField(max_length=80)
    members = models.ManyToManyField("accounts.Membership", related_name="cohorts")

    class Meta:
        constraints: ClassVar[list] = [
            models.UniqueConstraint(fields=["organization", "name"], name="cohort_name")
        ]


class Player(models.Model):
    id = models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)
    enrollment = models.ForeignKey("catalog.Enrollment", on_delete=models.CASCADE)
    room = models.UUIDField()
    season = models.CharField(max_length=7)
    active = models.BooleanField(default=False)
    ranked = models.BooleanField(default=False)
    suspended = models.BooleanField(default=False)
    answers = models.JSONField(default=list)
    points = models.PositiveSmallIntegerField(default=0)
    muted = models.ManyToManyField("self", symmetrical=False, related_name="muted_by")

    class Meta:
        constraints: ClassVar[list] = [
            models.UniqueConstraint(
                fields=["enrollment", "season", "room"], name="one_player_per_room"
            )
        ]

    @property
    def alias(self):
        return "Ipê-" + self.pk.hex[:14]


class Report(models.Model):
    id = models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)
    author = models.ForeignKey(Player, on_delete=models.CASCADE, related_name="reports")
    subject = models.ForeignKey(Player, on_delete=models.CASCADE, related_name="flags")
    reason = models.CharField(max_length=20)
    resolved = models.BooleanField(default=False)

    class Meta:
        constraints: ClassVar[list] = [
            models.UniqueConstraint(fields=["author", "subject"], name="one_report_per_pair")
        ]
