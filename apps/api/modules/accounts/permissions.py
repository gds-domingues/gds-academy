"""Permissões por papel derivadas do vínculo ativo, nunca de dados do cliente."""

from __future__ import annotations

from rest_framework.permissions import BasePermission
from rest_framework.request import Request
from rest_framework.views import APIView

from .services import user_has_role


class HasRole(BasePermission):
    """Exige ao menos um dos papéis declarados na view (``required_roles``)."""

    message = "Acesso não autorizado."

    def has_permission(self, request: Request, view: APIView) -> bool:
        required = getattr(view, "required_roles", ())
        if not required:
            return True
        user = request.user
        if not user.is_authenticated:
            return False
        return any(user_has_role(user, role) for role in required)
