from django.db import models


class ActiveTime(models.Model):
    """Tempo visível até o último salvamento, independente da rubrica."""

    item = models.OneToOneField("attempts.AttemptItem", on_delete=models.CASCADE, primary_key=True)
    seconds = models.PositiveIntegerField()
