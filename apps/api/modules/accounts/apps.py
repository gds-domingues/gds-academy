from __future__ import annotations

from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "modules.accounts"
    label = "accounts"
    verbose_name = "Contas e acesso"

    def ready(self) -> None:
        from . import schema, signals  # noqa: F401
