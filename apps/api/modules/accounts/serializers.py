"""DTOs e contrato de erro do domínio de contas."""

from __future__ import annotations

from drf_spectacular.utils import OpenApiResponse
from rest_framework import serializers, status


class ErrorSerializer(serializers.Serializer):
    code = serializers.CharField(read_only=True)
    message = serializers.CharField(read_only=True)
    fields = serializers.DictField(
        child=serializers.ListField(child=serializers.CharField()),
        read_only=True,
    )
    request_id = serializers.CharField(read_only=True)


ERROR_RESPONSES: dict[int, OpenApiResponse] = {
    status.HTTP_400_BAD_REQUEST: OpenApiResponse(
        response=ErrorSerializer, description="Dados inválidos."
    ),
    status.HTTP_401_UNAUTHORIZED: OpenApiResponse(
        response=ErrorSerializer, description="Autenticação necessária ou inválida."
    ),
    status.HTTP_403_FORBIDDEN: OpenApiResponse(
        response=ErrorSerializer, description="Sem autorização, CSRF inválido ou bloqueio."
    ),
    status.HTTP_404_NOT_FOUND: OpenApiResponse(
        response=ErrorSerializer, description="Recurso inexistente ou alheio."
    ),
    status.HTTP_405_METHOD_NOT_ALLOWED: OpenApiResponse(
        response=ErrorSerializer, description="Método não permitido."
    ),
    status.HTTP_429_TOO_MANY_REQUESTS: OpenApiResponse(
        response=ErrorSerializer, description="Limite de requisições excedido."
    ),
    status.HTTP_500_INTERNAL_SERVER_ERROR: OpenApiResponse(
        response=ErrorSerializer, description="Erro interno."
    ),
}


class CsrfResponseSerializer(serializers.Serializer):
    csrf_token = serializers.CharField(read_only=True)


class LoginRequestSerializer(serializers.Serializer):
    username = serializers.CharField(max_length=150, trim_whitespace=True)
    password = serializers.CharField(max_length=128, write_only=True, trim_whitespace=False)


class OrganizationScopeSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    name = serializers.CharField(read_only=True)
    slug = serializers.CharField(read_only=True)
    is_demo = serializers.BooleanField(read_only=True)


class MeSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    username = serializers.CharField(read_only=True)
    display_name = serializers.CharField(read_only=True)
    email = serializers.EmailField(read_only=True, allow_blank=True)
    language = serializers.CharField(read_only=True)
    timezone = serializers.CharField(read_only=True)
    roles = serializers.ListField(child=serializers.CharField(), read_only=True)
    organization = OrganizationScopeSerializer(read_only=True)
