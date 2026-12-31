from __future__ import annotations

from django.apps import AppConfig


class QuestionsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "modules.questions"
    label = "questions"
    verbose_name = "Banco de questões"
