"""Restringe a conta pública de teste no login e ao recuperar a sessão."""

from django.contrib.auth.backends import ModelBackend

from .models import Role
from .policies import demo_mode_enabled


class AcademyBackend(ModelBackend):
    def user_can_authenticate(self, user):
        if not super().user_can_authenticate(user):
            return False
        if not user.demo_student:
            return True
        if not demo_mode_enabled() or user.is_staff or user.is_superuser:
            return False
        roles = user.memberships.filter(is_active=True)
        return (
            roles.count() == 1
            and roles.filter(organization__is_demo=True, role=Role.STUDENT).exists()
            and not user.groups.exists()
            and not user.user_permissions.exists()
        )
