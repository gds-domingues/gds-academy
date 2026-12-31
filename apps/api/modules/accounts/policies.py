"""Políticas de ambiente compartilhadas pelo domínio de contas."""

from __future__ import annotations

from django.conf import settings


def demo_mode_enabled() -> bool:
    """Dados e contas de demonstração só existem quando DEMO_MODE está ativo."""

    return bool(getattr(settings, "DEMO_MODE", False))
