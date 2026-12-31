from hashlib import sha256
from time import monotonic

from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.utils import timezone

from base.exceptions import APIError
from modules.accounts.models import User
from modules.assessment.attempts.models import Attempt
from modules.assessment.attempts.services import conflict
from modules.catalog.models import Chapter
from modules.catalog.services import not_found_error
from modules.content.models import LessonSection
from modules.content.services import lessons_for_chapter
from modules.exams.guards import active_exams
from modules.insights.services import scope
from modules.memory.services import accessible

from .adapter import explain
from .models import Consultation


def guard(user):
    membership, entries = scope(user)
    criteria = {
        "enrollment__user": user,
        "enrollment__organization": membership.organization,
        "enrollment__is_active": True,
    }
    if (
        Attempt.objects.filter(status="in_progress", **criteria).exists()
        or active_exams().filter(**criteria).exists()
    ):
        raise conflict("ARGUS fica indisponível durante avaliações formais.")
    return entries


def daily(user):
    return Consultation.objects.filter(
        enrollment__user=user,
        created__gte=timezone.now().replace(hour=0, minute=0, second=0, microsecond=0),
    ).count()


def dashboard(user):
    entries = guard(user)
    saved = (
        Consultation.objects.filter(enrollment__in=entries).exclude(query="").order_by("-created")
    )
    return {
        "editions": [{"id": e.edition_id, "title": e.edition.book.title} for e in entries],
        "remaining": max(0, settings.ARGUS_DAILY_LIMIT - daily(user)),
        "extractive": settings.ARGUS_EXTRACTIVE,
        "saved": list(
            saved.values("id", "query", "mode", "profile", "explanation", "enrollment__edition_id")[
                :30
            ]
        ),
    }


def source_rows(entry):
    for chapter in Chapter.objects.filter(pk__in=accessible([entry])).order_by("position"):
        lessons = lessons_for_chapter(chapter)
        for row in (
            LessonSection.objects.filter(lesson__in=lessons)
            .select_related("lesson")
            .order_by("lesson__position", "position")
            .iterator(chunk_size=100)
        ):
            yield {
                "id": str(row.pk),
                "lesson": str(row.lesson_id),
                "anchor": row.anchor,
                "title": row.lesson.title + " · " + row.title,
                "body": row.body,
            }


def cancel_key(user, request_id):
    return f"argus-cancel:{user.pk}:{request_id}"


def ask(user, data):
    from .retrieval import rank

    entries = guard(user)
    entry = entries.filter(edition_id=data["edition"]).first()
    if not entry:
        raise not_found_error()
    if daily(user) >= settings.ARGUS_DAILY_LIMIT:
        raise APIError(
            code="budget", status_code=429, message="Limite diário de consultas atingido."
        )
    started = monotonic()

    def check():
        if monotonic() - started > 6 or cache.get(cancel_key(user, data["request_id"])):
            raise conflict("Consulta cancelada ou tempo esgotado. Tente uma busca mais específica.")

    check()
    sections = {}
    digest = sha256(data["query"].encode())
    for i, row in enumerate(source_rows(entry)):
        if i % 80 == 0:
            check()
        sections[row["id"]] = row
        digest.update(repr(row).encode())
    cache_key = f"argus-v1:{entry.organization_id}:{user.pk}:{entry.pk}:{digest.hexdigest()}"
    matches = cache.get(cache_key)
    if matches is None:
        matches = [s["id"] for s in rank(data["query"], list(sections.values()), limit=3)]
        cache.set(cache_key, matches, timeout=180)
    check()
    with transaction.atomic():
        User.objects.select_for_update().get(pk=user.pk)
        if daily(user) >= settings.ARGUS_DAILY_LIMIT:
            raise APIError(
                code="budget", status_code=429, message="Limite diário de consultas atingido."
            )
        current = guard(user).select_for_update(of=("self",)).filter(pk=entry.pk).first()
        if not current:
            raise not_found_error()
        visible = (
            {r["id"]: r for r in source_rows(current) if r["id"] in matches} if matches else {}
        )
        sources = [visible[k] for k in matches if k in visible and visible[k] == sections.get(k)]
        result = explain(
            data["query"],
            data["mode"],
            data["profile"],
            data.get("explanation", ""),
            sources,
            settings.ARGUS_EXTRACTIVE,
        )
        check()
        guard(user)
        record = Consultation.objects.create(
            enrollment=entry,
            mode=data["mode"],
            profile=data["profile"],
            query=data["query"] if data.get("consent") else "",
            explanation=data.get("explanation", "") if data.get("consent") else "",
            sources=[s["id"] for s in sources],
        )
        return {**result, "id": record.pk, "saved": bool(record.query)}


def command(user, data):
    if data["action"] == "cancel":
        cache.set(cancel_key(user, data["request_id"]), True, timeout=30)
        return {"cancelled": True}
    if data["action"] == "ask":
        return ask(user, data)
    _, entries = scope(user)
    record = Consultation.objects.filter(pk=data["id"], enrollment__in=entries).first()
    if not record:
        raise not_found_error()
    if data["action"] == "contest":
        record.contested = True
        record.save(update_fields=["contested"])
    else:
        record.query = record.explanation = ""
        record.save(update_fields=["query", "explanation"])
    return {"ok": True}
