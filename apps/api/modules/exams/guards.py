from django.utils import timezone

from modules.assessment.attempts.services import conflict

from .models import Simulation


def active_exams():
    return Simulation.objects.filter(finished__isnull=True, deadline__gt=timezone.now())


def require_study(enrollment):
    if active_exams().filter(enrollment=enrollment).exists():
        raise conflict("Revisão, treino e tutor ficam pausados durante o simulado.")
