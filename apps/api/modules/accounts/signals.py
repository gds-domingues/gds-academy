"""Sinais de domínio: toda conta nova recebe perfil e escopo pessoal."""

from __future__ import annotations

from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import User
from .services import ensure_user_scope


@receiver(post_save, sender=User)
def create_user_scope(
    sender: type[User],
    instance: User,
    created: bool,
    raw: bool = False,
    **kwargs: object,
) -> None:
    if created and not raw:
        ensure_user_scope(instance)
