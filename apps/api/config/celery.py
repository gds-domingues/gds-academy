"""Aplicação Celery compartilhada por API, worker e agendador."""

from __future__ import annotations

import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("gds_academy")
app.config_from_object("django.conf:settings", namespace="CELERY")
app.autodiscover_tasks()
