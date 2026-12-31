from collections import Counter
from random import SystemRandom
from uuid import uuid4

from django.db import transaction
from django.db.models import Count, prefetch_related_objects

from base.exceptions import APIError
from modules.accounts.services import primary_membership
from modules.catalog.models import Enrollment
from modules.catalog.services import get_visible_chapter, not_found_error, require_chapter_access
from modules.questions.services import selectable_versions

from ..selection.planner import select
from .models import Attempt, AttemptItem, PoolAlert


def conflict(message):
    return APIError(code="conflict", status_code=409, message=message)


def lock_enrollment(user, chapter):
    from modules.exams.guards import require_study

    current = require_chapter_access(user, chapter)
    row = (
        Enrollment.objects.select_for_update()
        .filter(
            pk=current.pk,
            is_active=True,
            user=user,
            organization_id=primary_membership(user).organization_id,
        )
        .first()
    )
    if row is None:
        raise not_found_error()
    require_study(row)
    return row


def owned(user, pk, *, lock=False):
    qs = Attempt.objects.filter(
        pk=pk,
        enrollment__user=user,
        enrollment__is_active=True,
        enrollment__organization_id=primary_membership(user).organization_id,
    )
    attempt = qs.first()
    if attempt is None:
        raise not_found_error()
    chapter = get_visible_chapter(attempt.chapter_id)
    enrollment = lock_enrollment(user, chapter) if lock else require_chapter_access(user, chapter)
    if enrollment.pk != attempt.enrollment_id:
        raise not_found_error()
    if lock:
        attempt = qs.select_for_update(of=("self",)).get()
    attempt.enrollment = enrollment
    attempt.chapter = chapter
    return attempt


def items_for(attempt):
    return list(attempt.items.select_related("version").prefetch_related("version__choices"))


def item_payload(item):
    choices = item.choices()
    return {
        "slot": item.slot,
        "stem": item.version.stem,
        "options": [{"id": token, "text": choices[key].text} for token, key in item.options],
        "revision": item.revision,
        "selected": str(item.selected) if item.selected else None,
        "confidence": item.confidence,
        "flagged": item.flagged,
    }


def payload(attempt):
    items = items_for(attempt)
    return {
        "id": str(attempt.pk),
        "status": attempt.status,
        "items": [item_payload(item) for item in items],
        "repeated": attempt.selection["repeated"],
        "limited_pool": attempt.selection["available"] < 40,
    }


def candidate_pool(chapter):
    # Filtre com os mesmos direitos e carregue o conteúdo só para as famílias sorteadas.
    return (
        selectable_versions(chapter=chapter)
        .select_related(None)
        .prefetch_related(None)
        .only("id", "family_id", "version", "objective_id", "difficulty")
        .order_by("family_id", "-version")
    )


def new_attempt(enrollment, chapter, previous=None):
    history = AttemptItem.objects.filter(
        attempt__enrollment=enrollment,
        attempt__chapter=chapter,
        attempt__mode="chapter",
        attempt__status="graded",
    )
    counts = Counter(
        dict(
            history.order_by()
            .values("family_id")
            .annotate(n=Count("pk"))
            .values_list("family_id", "n")
        )
    )
    seen = Counter(
        dict(
            history.order_by()
            .values("version__objective_id")
            .annotate(n=Count("pk"))
            .values_list("version__objective_id", "n")
        )
    )
    recent = set(previous.items.values_list("family_id", flat=True)) if previous else set()
    versions = candidate_pool(chapter)
    selected, info = select(versions, recent, counts, seen)
    if not selected:
        PoolAlert.objects.update_or_create(
            chapter=chapter, defaults={"eligible": info["available"]}
        )
        return None
    prefetch_related_objects(selected, "choices")
    PoolAlert.objects.filter(chapter=chapter).delete()
    attempt = Attempt.objects.create(
        enrollment=enrollment,
        chapter=chapter,
        retry_of=previous,
        policy={"size": 20, "threshold_exclusive": 80, "possible": 2000, "version": 1},
        selection=info,
    )
    items = []
    rng = SystemRandom()
    for slot, version in enumerate(selected, 1):
        options = [[str(uuid4()), str(c.pk)] for c in version.choices.all()]
        rng.shuffle(options)
        items.append(
            AttemptItem(
                attempt=attempt,
                slot=slot,
                version=version,
                family_id=version.family_id,
                options=options,
            )
        )
    AttemptItem.objects.bulk_create(items)
    return attempt


def insufficient_pool():
    return APIError(
        code="insufficient_pool",
        status_code=422,
        message="O capítulo ainda não tem 20 questões disponíveis. A equipe editorial foi avisada.",
    )


def start(user, chapter_id):
    chapter = get_visible_chapter(chapter_id)
    with transaction.atomic():
        enrollment = lock_enrollment(user, chapter)
        latest = (
            Attempt.objects.filter(enrollment=enrollment, chapter=chapter, mode="chapter")
            .order_by("-started_at", "-id")
            .first()
        )
        if latest:
            if latest.status != "in_progress":
                raise conflict("Consulte o resultado para iniciar uma nova tentativa.")
            return payload(latest), False
        attempt = new_attempt(enrollment, chapter)
        if attempt:
            return payload(attempt), True
    # Preserva o alerta editorial mesmo quando o aluno recebe 422.
    raise insufficient_pool()


@transaction.atomic
def save(user, pk, slot, data):
    attempt = owned(user, pk, lock=True)
    if attempt.status != "in_progress":
        raise conflict("Esta prova já foi encerrada.")
    item = attempt.items.filter(slot=slot).select_related("version").first()
    if item is None:
        raise not_found_error()
    if item.revision != data["revision"]:
        raise conflict("Resposta alterada em outra sessão. Recarregue a prova.")
    selected = data["selected"]
    if selected is not None and str(selected) not in dict(item.options):
        raise APIError(code="invalid_option", message="Alternativa inválida para esta questão.")
    item.selected = selected
    item.confidence = data.get("confidence")
    item.flagged = data.get("flagged", item.flagged)
    item.revision += 1
    item.save(update_fields=["selected", "revision", "confidence", "flagged", "updated_at"])
    if data.get("active_seconds"):
        from modules.insights.models import ActiveTime

        timer, _ = ActiveTime.objects.get_or_create(item=item, defaults={"seconds": 0})
        timer.seconds += data["active_seconds"]
        timer.save(update_fields=["seconds"])
    return item_payload(item)
