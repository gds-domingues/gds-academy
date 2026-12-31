"""Serviços transacionais de escopo pessoal, perfil e papéis."""

from __future__ import annotations

from typing import Any

from django.db import transaction
from django.db.models import QuerySet
from rest_framework.exceptions import PermissionDenied

from .models import Membership, Organization, Profile, Role, User
from .policies import demo_mode_enabled


def personal_slug(user: User) -> str:
    """Identificador opaco e estável da organização pessoal de uma conta."""

    return f"pessoal-{user.pk.hex[:16]}"


@transaction.atomic
def ensure_user_scope(user: User) -> Profile:
    """Garante perfil e organização pessoal com papel inicial, de forma idempotente."""

    profile, created = Profile.objects.get_or_create(user=user)
    if not created or Membership.objects.filter(user=user).exists():
        return profile

    organization, _ = Organization.objects.get_or_create(
        slug=personal_slug(user),
        defaults={
            "name": f"Conta {user.username}",
            "is_demo": demo_mode_enabled(),
        },
    )
    role = Role.ADMIN if user.is_superuser else Role.STUDENT
    Membership.objects.get_or_create(
        organization=organization,
        user=user,
        defaults={"role": role, "is_active": True},
    )
    return profile


def active_memberships(user: User) -> QuerySet[Membership]:
    memberships = (
        Membership.objects.filter(user=user, is_active=True)
        .select_related("organization")
        .order_by("-preferred", "created_at", "id")
    )
    if not demo_mode_enabled():
        memberships = memberships.filter(organization__is_demo=False)
    return memberships


def primary_membership(user: User) -> Membership:
    membership = active_memberships(user).first()
    if membership is None:
        raise PermissionDenied("Conta sem vínculo ativo.")
    return membership


def user_roles(user: User) -> list[str]:
    current = active_memberships(user).first()
    return [current.role] if current else []


def user_has_role(user: User, role: str) -> bool:
    return role in user_roles(user)


def build_me_payload(user: User) -> dict[str, Any]:
    primary = primary_membership(user)
    profile = user.profile
    organization = primary.organization
    return {
        "id": user.pk,
        "username": user.username,
        "display_name": user.display_name or user.username,
        "email": user.email,
        "language": profile.language,
        "timezone": profile.timezone_name,
        "roles": [primary.role],
        "organization": {
            "id": organization.pk,
            "name": organization.name,
            "slug": organization.slug,
            "is_demo": organization.is_demo,
        },
    }
