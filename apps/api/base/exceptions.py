"""Formato estável de erro: {code, message, fields, request_id}."""

from __future__ import annotations

import logging
import math
from collections.abc import Mapping
from typing import Any

from django.core.exceptions import PermissionDenied as DjangoPermissionDenied
from django.http import Http404
from rest_framework import status
from rest_framework.exceptions import (
    APIException,
    AuthenticationFailed,
    MethodNotAllowed,
    NotAcceptable,
    NotAuthenticated,
    NotFound,
    ParseError,
    PermissionDenied,
    Throttled,
    UnsupportedMediaType,
    ValidationError,
)
from rest_framework.response import Response
from rest_framework.views import exception_handler as drf_exception_handler

from .request_context import resolve_request_id

logger = logging.getLogger(__name__)


class APIError(APIException):
    """Erro de domínio com código estável, mensagem pública e campos."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_code = "request_error"
    default_detail = "Não foi possível processar a requisição."

    def __init__(
        self,
        *,
        code: str | None = None,
        message: str | None = None,
        fields: Mapping[str, Any] | None = None,
        status_code: int | None = None,
    ) -> None:
        resolved_code = code or self.default_code
        resolved_message = message or self.default_detail
        super().__init__(detail=resolved_message, code=resolved_code)
        self.code = resolved_code
        self.public_message = resolved_message
        self.fields = normalise_fields(fields or {})
        if status_code is not None:
            self.status_code = status_code


def _messages(value: Any) -> list[str]:
    if isinstance(value, Mapping):
        collected: list[str] = []
        for item in value.values():
            collected.extend(_messages(item))
        return collected or ["Valor inválido."]
    if isinstance(value, (list, tuple)):
        collected = []
        for item in value:
            collected.extend(_messages(item))
        return collected or ["Valor inválido."]
    text = str(value).strip()
    return [text] if text else ["Valor inválido."]


def normalise_fields(fields: Any) -> dict[str, list[str]]:
    """Converte detalhes de validação em mapa campo -> lista de mensagens."""

    if not fields:
        return {}
    if not isinstance(fields, Mapping):
        return {"non_field_errors": _messages(fields)}
    result: dict[str, list[str]] = {}
    for key, value in fields.items():
        name = str(key)
        if isinstance(value, Mapping):
            nested = normalise_fields(value)
            if nested:
                for subkey, messages in nested.items():
                    dotted = name if subkey == "non_field_errors" else f"{name}.{subkey}"
                    result[dotted] = messages
            else:
                result[name] = ["Valor inválido."]
        else:
            result[name] = _messages(value)
    return result


def error_payload(
    *,
    code: str,
    message: str,
    fields: Mapping[str, Any] | None,
    request_id: str,
) -> dict[str, Any]:
    return {
        "code": code,
        "message": message,
        "fields": normalise_fields(fields or {}),
        "request_id": request_id,
    }


def api_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    """Traduz exceções DRF/Django para o contrato público de erro."""

    request = context.get("request") if context else None
    request_id = resolve_request_id(request)

    if isinstance(exc, APIError):
        payload = error_payload(
            code=exc.code,
            message=exc.public_message,
            fields=exc.fields,
            request_id=request_id,
        )
        return Response(payload, status=exc.status_code)

    if isinstance(exc, ValidationError):
        return Response(
            error_payload(
                code="validation_error",
                message="Dados inválidos.",
                fields=exc.detail,
                request_id=request_id,
            ),
            status=status.HTTP_400_BAD_REQUEST,
        )

    known: list[tuple[type[Exception], int, str, str]] = [
        (NotAuthenticated, 401, "authentication_required", "Autenticação necessária."),
        (AuthenticationFailed, 401, "authentication_failed", "Credenciais inválidas."),
        (PermissionDenied, 403, "permission_denied", "Acesso não autorizado."),
        (NotFound, 404, "not_found", "Recurso não encontrado."),
        (MethodNotAllowed, 405, "method_not_allowed", "Método não permitido."),
        (NotAcceptable, 406, "not_acceptable", "Formato de resposta não aceito."),
        (ParseError, 400, "malformed_payload", "Corpo da requisição inválido."),
        (UnsupportedMediaType, 415, "unsupported_media_type", "Tipo de mídia não suportado."),
        (Throttled, 429, "rate_limited", "Muitas requisições. Tente novamente em breve."),
    ]
    for exc_type, status_code, code, message in known:
        if isinstance(exc, exc_type):
            response = Response(
                error_payload(code=code, message=message, fields={}, request_id=request_id),
                status=status_code,
            )
            if isinstance(exc, Throttled) and exc.wait is not None:
                response["Retry-After"] = str(max(1, math.ceil(float(exc.wait))))
            return response

    if isinstance(exc, Http404):
        return Response(
            error_payload(
                code="not_found",
                message="Recurso não encontrado.",
                fields={},
                request_id=request_id,
            ),
            status=status.HTTP_404_NOT_FOUND,
        )

    if isinstance(exc, DjangoPermissionDenied):
        return Response(
            error_payload(
                code="permission_denied",
                message="Acesso não autorizado.",
                fields={},
                request_id=request_id,
            ),
            status=status.HTTP_403_FORBIDDEN,
        )

    if isinstance(exc, APIException):
        response = drf_exception_handler(exc, context)
        if response is not None:
            code = getattr(exc, "default_code", "request_error")
            response.data = error_payload(
                code=str(code),
                message="Não foi possível processar a requisição.",
                fields={},
                request_id=request_id,
            )
            return response

    logger.error(
        "api.unhandled_exception",
        extra={
            "error_type": type(exc).__name__,
            "path": getattr(request, "path", ""),
        },
    )
    return Response(
        error_payload(
            code="internal_error",
            message="Erro interno do servidor.",
            fields={},
            request_id=request_id,
        ),
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )
