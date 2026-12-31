from django.core.management.base import BaseCommand

from modules.assessment.grading.models import GradedEvent
from modules.rewards.services import process_event


class Command(BaseCommand):
    help = "Retoma eventos pendentes de avaliações encerradas."

    def handle(self, *args, **options):
        events = GradedEvent.objects.filter(processed_at=None).order_by("created_at", "pk")
        count = 0
        for event in events.iterator():
            process_event(event)
            count += 1
        self.stdout.write(f"Eventos processados: {count}")
