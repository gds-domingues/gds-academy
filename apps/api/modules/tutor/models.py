from uuid import uuid4

from django.db import models


class Consultation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4, editable=False)
    enrollment = models.ForeignKey("catalog.Enrollment", on_delete=models.CASCADE)
    created = models.DateTimeField(auto_now_add=True, db_index=True)
    version = models.PositiveSmallIntegerField(default=1)
    sources = models.JSONField(default=list)
    mode = models.CharField(max_length=20)
    profile = models.CharField(max_length=20)
    contested = models.BooleanField(default=False)
    # Só preenchidos por consentimento explícito.
    query = models.CharField(max_length=500, blank=True)
    explanation = models.TextField(blank=True)
