import uuid
from typing import ClassVar

from django.db import models


class Grant(models.Model):
    """Uma emissão por prévia. A revogação é terminal para aquele código."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.UUIDField(unique=True, default=uuid.uuid4, editable=False)
    enrollment = models.ForeignKey("catalog.Enrollment", on_delete=models.CASCADE)
    lab = models.ForeignKey("labs.LabRun", null=True, on_delete=models.CASCADE)
    public = models.JSONField()
    private = models.JSONField()
    issued = models.DateTimeField(auto_now_add=True)
    revoked = models.DateTimeField(null=True)

    class Meta:
        constraints: ClassVar[list] = [
            models.UniqueConstraint(
                fields=["enrollment"],
                condition=models.Q(lab__isnull=True, revoked__isnull=True),
                name="one_live_certificate",
            ),
            models.UniqueConstraint(
                fields=["lab"],
                condition=models.Q(lab__isnull=False, revoked__isnull=True),
                name="one_live_share",
            ),
        ]
