import uuid
from typing import ClassVar

from django.db import models


class Collection(models.Model):
    """A permissão vem do operador, nunca do material."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    organization = models.ForeignKey("accounts.Organization", on_delete=models.PROTECT)
    edition = models.OneToOneField("catalog.Edition", on_delete=models.PROTECT)
    reference = models.CharField(max_length=160)
    can_process = models.BooleanField(default=False)
    can_adapt = models.BooleanField(default=False)
    can_display = models.BooleanField(default=False)
    created_by = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)


class Batch(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    collection = models.ForeignKey(Collection, on_delete=models.PROTECT, related_name="batches")
    author = models.ForeignKey("accounts.User", on_delete=models.PROTECT)
    asset = models.OneToOneField(
        "content.Asset", related_name="import_batch", on_delete=models.PROTECT
    )
    relative_path = models.CharField(max_length=250)
    digest = models.CharField(max_length=64)
    state = models.CharField(max_length=24, default="queued")
    error = models.CharField(max_length=64, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints: ClassVar = [
            models.UniqueConstraint(
                fields=["collection", "digest", "relative_path"], name="unique_import_source"
            )
        ]


class Record(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name="records")
    position = models.PositiveIntegerField()
    kind = models.CharField(max_length=24)
    payload = models.JSONField(default=dict)
    error = models.CharField(max_length=64, blank=True)
    state = models.CharField(max_length=24, default="draft")
    fingerprint = models.CharField(max_length=64, blank=True, db_index=True)

    class Meta:
        ordering: ClassVar = ["position"]
        constraints: ClassVar = [
            models.UniqueConstraint(fields=["batch", "position"], name="unique_import_position")
        ]
