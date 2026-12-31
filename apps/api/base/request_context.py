"""Identificador de requisição propagado por contexto e cabeçalho."""

from __future__ import annotations

import re
import uuid
from contextvars import ContextVar, Token

_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9._-]{8,64}$")
_request_id_var: ContextVar[str] = ContextVar("request_id", default="")


def valid_request_id(value: str | None) -> bool:
    return bool(value and _REQUEST_ID_RE.fullmatch(value))


def new_request_id() -> str:
    return uuid.uuid4().hex


def set_request_id(request_id: str) -> Token[str]:
    return _request_id_var.set(request_id)


def reset_request_id(token: Token[str]) -> None:
    _request_id_var.reset(token)


def current_request_id() -> str:
    return _request_id_var.get()


def resolve_request_id(request: object | None = None) -> str:
    if request is not None:
        value = getattr(request, "request_id", "")
        if isinstance(value, str) and value:
            return value
    return current_request_id() or new_request_id()
