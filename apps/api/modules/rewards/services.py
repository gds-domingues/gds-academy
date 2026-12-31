from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from modules.assessment.attempts.services import items_for
from modules.assessment.grading.models import GradedEvent
from modules.catalog.models import Origin

from .models import Evidence, XPEvent

RANKS = [
    (5, "Cyber Recruit"),
    (10, "Security Trainee"),
    (20, "Junior Security Analyst"),
    (30, "Security Analyst"),
    (40, "Senior Security Analyst"),
    (50, "Security Engineer"),
    (60, "Security Specialist"),
    (70, "Security Architect"),
    (80, "Principal Security Engineer"),
    (90, "Cybersecurity Strategist"),
    (99, "Cybersecurity Master"),
    (100, "Cybersecurity Legend"),
]


def level_for(total):
    level = max(i for i in range(1, 101) if 50 * (i - 1) * i <= total)
    return {
        "xp": total,
        "level": level,
        "rank": next(name for limit, name in RANKS if level <= limit),
        "remaining": 50 * level * (level + 1) - total if level < 100 else 0,
    }


def balance(user, membership, origin):
    events = XPEvent.objects.filter(
        user=user, organization_id=membership.organization_id, origin=origin
    )
    return level_for(events.aggregate(total=Sum("delta", default=0))["total"])


@transaction.atomic
def process_event(event):
    current = GradedEvent.objects.select_for_update().get(pk=event.pk)
    if current.processed_at:
        return
    result = current.result
    attempt = result.attempt
    if attempt.status != "graded":
        raise ValueError("A tentativa precisa estar encerrada.")
    enrollment = attempt.enrollment
    origin = enrollment.edition.book.origin

    awards = []
    evidence = []

    def grant(rule, source, amount):
        if origin == Origin.DEMO and not enrollment.organization.is_demo:
            return
        awards.append(
            XPEvent(
                user_id=enrollment.user_id,
                organization_id=enrollment.organization_id,
                origin=origin,
                rule=rule,
                source=source,
                result=result,
                delta=amount,
            )
        )

    items = items_for(attempt)
    for item in sorted(items, key=lambda i: i.family_id):
        choice = item.answer()
        credit = choice.score if choice else 0
        evidence.append(
            Evidence(
                item=item,
                credit=credit,
                confidence=item.confidence,
                observed_at=attempt.finished_at,
            )
        )
        if credit == 100:
            grant(
                "ideal",
                item.family_id,
                25 if item.version.difficulty in {"hard", "advanced", "challenge"} else 10,
            )
    if result.passed:
        grant("chapter", enrollment.chapter_progress.get(chapter=attempt.chapter).pk, 500)
    if result.perfect_count == len(items) == 20:
        grant("perfect", attempt.chapter_id, 500)
    if result.completed:
        grant("course", enrollment.edition_id, 5000)
    # A trava do evento e as chaves únicas protegem reentregas e concessões anteriores.
    Evidence.objects.bulk_create(evidence, ignore_conflicts=True)
    XPEvent.objects.bulk_create(awards, ignore_conflicts=True)
    current.processed_at = timezone.now()
    current.save(update_fields=["processed_at"])
