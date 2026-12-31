"""Limite de tentativas de login por origem e nome de usuário, sem armazenar texto puro."""

from __future__ import annotations

import hashlib
from typing import Any

from rest_framework.request import Request
from rest_framework.throttling import SimpleRateThrottle
from rest_framework.views import APIView


class LoginRateThrottle(SimpleRateThrottle):
    scope = "login"

    def get_cache_key(self, request: Request, view: APIView) -> str | None:
        if request.method != "POST":
            return None
        data: Any = request.data if isinstance(request.data, dict) else {}
        raw_username = data.get("username") if isinstance(data, dict) else None
        username = str(raw_username or "").strip().lower()
        remote = str(request.META.get("REMOTE_ADDR") or "")
        digest = hashlib.sha256(f"{remote}:{username}".encode()).hexdigest()
        return self.cache_format % {"scope": self.scope, "ident": digest}
