from __future__ import annotations

from django.apps import AppConfig


class ContentConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "modules.content"
    label = "content"
    verbose_name = "Conteúdo e inventário"
