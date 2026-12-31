"""Limite de tentativas de login por origem e nome de usuário, sem armazenar texto puro."""

from __future__ import annotations

import hashlib
from ipaddress import ip_address
from typing import TYPE_CHECKING, Any

from django.conf import settings
from rest_framework.request import Request
from rest_framework.throttling import SimpleRateThrottle

if TYPE_CHECKING:
    from rest_framework.views import APIView


def client_address(request: Request) -> str:
    # Somente no Compose, onde o proxy sobrescreve este campo e a API não publica porta.
    if settings.TRUST_GDS_PROXY:
        try:
            return str(ip_address(request.META.get("HTTP_X_GDS_CLIENT_IP", "")))
        except ValueError:
            pass
    return str(request.META.get("REMOTE_ADDR") or "")


class AccountThrottle(SimpleRateThrottle):
    """Cota por conta. Rotas sem sessão têm regras próprias."""

    scope = "user"

    def get_cache_key(self, request: Request, view: APIView) -> str | None:
        if not request.user.is_authenticated or request.method == "OPTIONS":
            return None
        return self.cache_format % {"scope": self.scope, "ident": request.user.pk}


class OriginThrottle(SimpleRateThrottle):
    """Usa o endereço do par de rede, sem confiar em cabeçalhos do navegador."""

    scope = "login_origin"

    def get_cache_key(self, request: Request, view: APIView) -> str | None:
        if request.method != "POST":
            return None
        remote = client_address(request)
        digest = hashlib.sha256(remote.encode()).hexdigest()
        return self.cache_format % {"scope": self.scope, "ident": digest}


class GuestThrottle(OriginThrottle):
    scope = "guest"


class VerifyThrottle(OriginThrottle):
    scope = "verify"


class LoginRateThrottle(SimpleRateThrottle):
    scope = "login"

    def get_cache_key(self, request: Request, view: APIView) -> str | None:
        if request.method != "POST":
            return None
        data: Any = request.data if isinstance(request.data, dict) else {}
        raw_username = data.get("username") if isinstance(data, dict) else None
        username = str(raw_username or "").strip().lower()
        remote = client_address(request)
        digest = hashlib.sha256(f"{remote}:{username}".encode()).hexdigest()
        return self.cache_format % {"scope": self.scope, "ident": digest}
