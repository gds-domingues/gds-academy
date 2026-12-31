import hashlib
from decimal import Decimal

from django.db import IntegrityError, transaction
from django.utils import timezone

from base.exceptions import APIError
from modules.assessment.attempts.models import Attempt
from modules.assessment.attempts.services import (
    conflict,
    insufficient_pool,
    items_for,
    new_attempt,
    owned,
    payload,
)
from modules.content.models import LessonSection
from modules.content.services import lessons_for_chapter
from modules.progress.services import record_result
from modules.rewards.services import process_event

from .models import GradedEvent, Result, Submission


def totals(credits, policy, *, strict=False):
    if len(credits) != policy["size"] or policy["possible"] != len(credits) * 100 or not credits:
        raise conflict("A prova está incompleta. Solicite uma conferência.")
    if any(
        c is not None and (type(c) is not int or c not in (0, 20, 50, 75, 100)) for c in credits
    ):
        raise conflict("Rubrica inválida.")
    perfect = credits.count(100)
    earned = perfect * 100 if strict else sum(c or 0 for c in credits)
    possible = policy["possible"]
    return {
        "earned": earned,
        "possible": possible,
        "perfect_count": perfect,
        "passed": earned * 100 > policy["threshold_exclusive"] * possible,
    }


def report(attempt, *, graded_items=None):
    if attempt.status != "graded":
        raise conflict("O resultado estará disponível após a entrega.")
    result = attempt.result
    sections = {
        section.title: (str(section.lesson_id), section.anchor)
        for section in LessonSection.objects.filter(lesson__in=lessons_for_chapter(attempt.chapter))
    }
    items = []
    for item in graded_items if graded_items is not None else items_for(attempt):
        choices = item.choices()
        selected = item.answer()
        version = item.version
        lesson, anchor = sections.get(version.source_section, (None, None))
        items.append(
            {
                "slot": item.slot,
                "stem": version.stem,
                "selected": str(item.selected) if selected else None,
                "credit": selected.score if selected else 0,
                "explanation": version.explanation,
                "source": {
                    "lesson": lesson,
                    "anchor": anchor,
                    "section": version.source_section,
                    "page": version.source_page_label,
                    "page_index": version.source_page_index,
                },
                "options": [
                    {
                        "id": token,
                        "text": choices[pk].text,
                        "credit": choices[pk].score,
                        "rationale": choices[pk].rationale,
                    }
                    for token, pk in item.options
                ],
            }
        )
    return {
        "id": str(attempt.pk),
        "earned": result.earned,
        "possible": result.possible,
        "percent": Decimal(result.earned * 100) / result.possible,
        "perfect_count": result.perfect_count,
        "passed": result.passed,
        "completed": result.completed,
        "next_chapter": str(result.next_chapter_id) if result.next_chapter_id else None,
        "items": items,
        "next_action": "complete" if result.completed else "advance" if result.passed else "review",
    }


@transaction.atomic
def submit(user, pk, key, confirm_blank=False):
    if not key or not key.strip() or len(key) > 128:
        raise APIError(
            code="invalid_key", message="Informe Idempotency-Key com até 128 caracteres."
        )
    attempt = owned(user, pk, lock=True)
    scope = {
        "user": user,
        "organization_id": attempt.enrollment.organization_id,
        "key_digest": hashlib.sha256(key.encode()).hexdigest(),
    }
    prior = Submission.objects.filter(**scope).first()
    if prior:
        if prior.result_id != attempt.pk or prior.confirmed != confirm_blank:
            raise conflict("Chave de envio já utilizada com outros dados.")
        return report(attempt)
    if attempt.status != "in_progress":
        raise conflict("Esta tentativa já foi entregue.")
    items = items_for(attempt)
    credits = [choice.score if (choice := item.answer()) else None for item in items]
    if None in credits and not confirm_blank:
        raise APIError(
            code="confirm_blank",
            message="Confirme a entrega com questões em branco.",
            status_code=409,
        )
    score = totals(credits, attempt.policy)
    attempt.status = "submitted"
    attempt.finished_at = timezone.now()
    attempt.save(update_fields=["status", "finished_at"])
    next_id, completed = record_result(attempt, score["earned"], score["passed"])
    result = Result.objects.create(
        attempt=attempt, **score, next_chapter_id=next_id, completed=completed
    )
    try:
        with transaction.atomic():
            Submission.objects.create(**scope, confirmed=confirm_blank, result=result)
    except IntegrityError as exc:
        raise conflict("Chave de envio em uso.") from exc
    event = GradedEvent.objects.create(result=result)
    attempt.status = "graded"
    attempt.save(update_fields=["status"])
    process_event(event)
    return report(attempt, graded_items=items)


def retry(user, pk):
    with transaction.atomic():
        prior = owned(user, pk, lock=True)
        if prior.status != "graded" or prior.result.passed:
            raise conflict("Nova tentativa disponível somente após reprovação.")
        current = Attempt.objects.filter(retry_of=prior).first()
        if current:
            if current.status != "in_progress":
                raise conflict("Consulte a tentativa mais recente.")
            return payload(current), False
        attempt = new_attempt(prior.enrollment, prior.chapter, previous=prior)
        if attempt:
            return payload(attempt), True
    raise insufficient_pool()
