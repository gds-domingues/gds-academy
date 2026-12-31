"""Endpoints de sessão, CSRF, login, logout e perfil autenticado."""

from __future__ import annotations

from typing import ClassVar

from django.contrib.auth import authenticate, login, logout
from django.middleware.csrf import get_token
from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from base.exceptions import APIError

from .authentication import enforce_csrf
from .serializers import (
    ERROR_RESPONSES,
    CsrfResponseSerializer,
    LoginRequestSerializer,
    MeSerializer,
)
from .services import build_me_payload
from .throttles import LoginRateThrottle, OriginThrottle


class CsrfView(APIView):
    """Inicializa o cookie CSRF na mesma origem."""

    authentication_classes: ClassVar[list[type]] = []
    permission_classes: ClassVar[list[type]] = [AllowAny]

    @extend_schema(
        tags=["auth"],
        operation_id="auth_csrf",
        responses={status.HTTP_200_OK: CsrfResponseSerializer, **ERROR_RESPONSES},
    )
    def get(self, request: Request) -> Response:
        token = get_token(request._request)
        return Response({"csrf_token": token}, status=status.HTTP_200_OK)


class LoginView(APIView):
    """Autentica por sessão Django, com CSRF explícito e limite de tentativas."""

    authentication_classes: ClassVar[list[type]] = []
    permission_classes: ClassVar[list[type]] = [AllowAny]
    throttle_classes: ClassVar[list[type]] = [OriginThrottle, LoginRateThrottle]

    @extend_schema(
        tags=["auth"],
        operation_id="auth_login",
        request=LoginRequestSerializer,
        responses={status.HTTP_200_OK: MeSerializer, **ERROR_RESPONSES},
    )
    def post(self, request: Request) -> Response:
        enforce_csrf(request)
        serializer = LoginRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        username = str(serializer.validated_data["username"])
        password = str(serializer.validated_data["password"])

        django_request = request._request
        user = authenticate(request=django_request, username=username, password=password)
        if user is None or not user.is_active:
            raise APIError(
                code="invalid_credentials",
                message="Usuário ou senha inválidos.",
                status_code=status.HTTP_401_UNAUTHORIZED,
            )

        # Valide o vínculo antes de persistir qualquer sessão autenticada.
        payload = MeSerializer(build_me_payload(user)).data
        django_request.session.cycle_key()
        login(django_request, user)
        return Response(payload, status=status.HTTP_200_OK)


class LogoutView(APIView):
    """Encerra a sessão e invalida a chave no servidor."""

    permission_classes: ClassVar[list[type]] = [IsAuthenticated]

    @extend_schema(
        tags=["auth"],
        operation_id="auth_logout",
        request=None,
        responses={
            status.HTTP_204_NO_CONTENT: OpenApiResponse(description="Sessão encerrada."),
            **ERROR_RESPONSES,
        },
    )
    def post(self, request: Request) -> Response:
        enforce_csrf(request)
        logout(request._request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    """Perfil e escopo derivados exclusivamente da sessão."""

    permission_classes: ClassVar[list[type]] = [IsAuthenticated]

    @extend_schema(
        tags=["auth"],
        operation_id="me_retrieve",
        responses={status.HTTP_200_OK: MeSerializer, **ERROR_RESPONSES},
    )
    def get(self, request: Request) -> Response:
        payload = MeSerializer(build_me_payload(request.user)).data
        return Response(payload, status=status.HTTP_200_OK)
