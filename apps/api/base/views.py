"""Endpoints de saúde e respostas JSON para erros fora do DRF."""

from __future__ import annotations

from typing import Any

from django.db import DatabaseError, connection
from django.http import HttpRequest, JsonResponse
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.decorators import (
    api_view,
    authentication_classes,
    permission_classes,
)
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response

from modules.accounts.serializers import ErrorSerializer

from .request_context import resolve_request_id


def database_is_ready() -> bool:
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except DatabaseError:
        return False
    return True


class LiveSerializer(serializers.Serializer):
    status = serializers.CharField()
    service = serializers.CharField()


class ReadySerializer(serializers.Serializer):
    status = serializers.CharField()
    checks = serializers.DictField(child=serializers.CharField())


@extend_schema(responses={200: LiveSerializer})
@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def health_live(request: Request) -> Response:
    """Processo vivo, sem depender de banco ou Redis."""

    return Response({"status": "ok", "service": "api"})


@extend_schema(responses={200: ReadySerializer, 503: ErrorSerializer})
@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def health_ready(request: Request) -> Response:
    """Pronto para tráfego quando o banco responde."""

    if not database_is_ready():
        payload = {
            "code": "service_unavailable",
            "message": "Serviço indisponível.",
            "fields": {},
            "request_id": resolve_request_id(request),
        }
        return Response(payload, status=503)
    return Response({"status": "ok", "checks": {"database": "ok"}})


def _json_error(
    request: HttpRequest,
    *,
    code: str,
    message: str,
    status: int,
    fields: dict[str, Any] | None = None,
) -> JsonResponse:
    return JsonResponse(
        {
            "code": code,
            "message": message,
            "fields": fields or {},
            "request_id": resolve_request_id(request),
        },
        status=status,
    )


def bad_request(request: HttpRequest, exception: Exception | None = None) -> JsonResponse:
    return _json_error(
        request,
        code="bad_request",
        message="Requisição inválida.",
        status=400,
    )


def permission_denied(request: HttpRequest, exception: Exception | None = None) -> JsonResponse:
    return _json_error(
        request,
        code="permission_denied",
        message="Acesso não autorizado.",
        status=403,
    )


def not_found(request: HttpRequest, exception: Exception | None = None) -> JsonResponse:
    return _json_error(
        request,
        code="not_found",
        message="Recurso não encontrado.",
        status=404,
    )


def server_error(request: HttpRequest) -> JsonResponse:
    return _json_error(
        request,
        code="internal_error",
        message="Erro interno do servidor.",
        status=500,
    )


def csrf_failure(request: HttpRequest, reason: str = "") -> JsonResponse:
    return _json_error(
        request,
        code="csrf_failed",
        message="Falha de verificação CSRF.",
        status=403,
    )
