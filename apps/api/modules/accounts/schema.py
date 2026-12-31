"""Extensão OpenAPI para a autenticação de sessão com CSRF do contrato."""

from __future__ import annotations

from typing import Any

from django.conf import settings
from drf_spectacular.extensions import OpenApiAuthenticationExtension


class CsrfSessionAuthenticationScheme(OpenApiAuthenticationExtension):
    """Documenta o cookie de sessão usado pelos endpoints privados."""

    target_class = "modules.accounts.authentication.CsrfSessionAuthentication"
    name = "cookieAuth"

    def get_security_definition(self, auto_schema: Any) -> dict[str, Any]:
        return {
            "type": "apiKey",
            "in": "cookie",
            "name": settings.SESSION_COOKIE_NAME,
            "description": (
                "Sessão Django (cookie HttpOnly). Mutações exigem o cabeçalho "
                "X-CSRFToken igual ao token obtido em GET /api/v1/auth/csrf."
            ),
        }
