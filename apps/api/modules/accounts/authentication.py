"""Autenticação de sessão com CSRF traduzido para o contrato estável de erro."""

from __future__ import annotations

from typing import TYPE_CHECKING

from rest_framework import status
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import PermissionDenied
from rest_framework.request import Request

if TYPE_CHECKING:
    from base.exceptions import APIError


def csrf_error() -> APIError:
    # Import tardio: DRF carrega esta classe durante a inicialização de
    # rest_framework.views, e base.exceptions depende desse módulo.
    from base.exceptions import APIError as DomainAPIError

    return DomainAPIError(
        code="csrf_failed",
        message="Falha de verificação CSRF.",
        status_code=status.HTTP_403_FORBIDDEN,
    )


def _run_csrf_check(request: Request) -> None:
    # Usa a requisição Django subjacente para que a verificação CSRF ocorra antes
    # do parser DRF: um POST sem corpo (logout) não deve virar 415 antes do 403.
    try:
        SessionAuthentication().enforce_csrf(request._request)
    except PermissionDenied as exc:
        raise csrf_error() from exc


def enforce_csrf(request: Request) -> None:
    """Aplica proteção CSRF também em rotas anônimas, como o login."""

    _run_csrf_check(request)


class CsrfSessionAuthentication(SessionAuthentication):
    """Sessão Django com 403 ``csrf_failed`` em vez de mensagem genérica."""

    def enforce_csrf(self, request: Request) -> None:
        _run_csrf_check(request)
