from datetime import timedelta
from random import SystemRandom
from uuid import NAMESPACE_URL, uuid4, uuid5
from zoneinfo import ZoneInfo

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from modules.assessment.attempts.models import Attempt
from modules.assessment.attempts.services import conflict
from modules.catalog.services import not_found_error
from modules.insights.services import scope
from modules.memory.models import Recall, Schedule
from modules.memory.services import accessible, local_day, records
from modules.questions.services import selectable_versions

from .models import Practice, XPEvent

MODES = {
    "blitz": 10,
    "precision": 10,
    "survival": 10,
    "diagnostic": 3,
    "random": 5,
    "investigation": 3,
    "career": 3,
    "puzzle": 3,
    "daily": 3,
    "redemption": 5,
}


def preferences(membership):
    return Schedule.objects.filter(membership=membership).first() or Schedule(membership=membership)


def choose(entry, mode, size):
    chapters = accessible([entry])
    if Attempt.objects.filter(enrollment=entry, status="in_progress").exists():
        raise conflict("Conclua a prova em andamento antes de praticar.")
    candidates = (
        selectable_versions(edition=entry.edition)
        .filter(family__chapter_id__in=chapters)
        .order_by("family_id", "-version")
    )
    pool = {}
    for version in candidates:
        pool.setdefault(version.family_id, version)
    rng = SystemRandom()
    versions = list(pool.values())
    rng.shuffle(versions)
    if mode in {"redemption", "daily"}:
        rows, _ = records([entry], chapters)
        errors = {r.item.family_id for r in rows if r.credit < 100}
        if mode == "redemption":
            versions = [v for v in versions if v.family_id in errors]
        else:
            versions.sort(key=lambda v: v.family_id not in errors)
    if mode == "diagnostic":
        distinct = {v.objective_id: v for v in versions}
        versions = list(distinct.values()) + [v for v in versions if v not in distinct.values()]
    amount = size if mode == "random" else MODES[mode]
    if not versions or (mode != "redemption" and len(versions) < amount):
        raise conflict("Ainda não há decisões suficientes para esse treino. Escolha outro modo.")
    questions = []
    for version in versions[:amount]:
        options = [[str(uuid4()), str(c.pk)] for c in version.choices.all()]
        rng.shuffle(options)
        if mode == "puzzle":
            objectives = {
                str(v.objective_id) for v in versions if v.objective_id != version.objective_id
            }
            if not objectives:
                raise conflict("Este jogo precisa de dois objetivos distintos.")
            labels = [str(version.objective_id), *sorted(objectives)[:3]]
            rng.shuffle(labels)
            options = [[str(uuid4()), key] for key in labels]
        questions.append({"version": str(version.pk), "options": options})
    return questions


def material(session):
    from modules.exams.guards import require_study

    entry = session.enrollment
    require_study(entry)
    if Attempt.objects.filter(enrollment=entry, status="in_progress").exists():
        raise conflict("Durante a prova o treino fica pausado.")
    versions = {
        str(v.pk): v
        for v in selectable_versions(edition=entry.edition).filter(
            pk__in=[q["version"] for q in session.questions],
            family__chapter_id__in=accessible([entry]),
        )
    }
    if len(versions) != len(session.questions):
        raise conflict("O material mudou. Encerre o treino e comece outro.")
    from modules.catalog.models import Objective

    names = {}
    if session.mode == "puzzle":
        names = {
            str(o.pk): o.title
            for o in Objective.objects.filter(
                origin=entry.edition.book.origin,
                pk__in=[key for q in session.questions for _, key in q["options"]],
            )
        }
    output = []
    for q in session.questions:
        v = versions[q["version"]]
        choices = {str(c.pk): c for c in v.choices.all()}
        options = []
        for token, key in q["options"]:
            if session.mode == "puzzle":
                text = names[key]
                credit = 100 if key == str(v.objective_id) else 0
                reason = v.objective.title
            else:
                choice = choices[key]
                text, credit, reason = choice.text, choice.score, choice.rationale
            options.append({"id": token, "text": text, "credit": credit, "reason": reason})
        output.append(
            {
                "stem": v.stem,
                "objective": v.objective.title,
                "explanation": v.explanation,
                "options": options,
                "source": v.source_section,
            }
        )
    return output


def streak(days, today, rest):
    if not days:
        return 0
    count = 0
    cursor = today
    while cursor >= min(days):
        if cursor in days:
            count += 1
        elif cursor != today and cursor.weekday() not in rest:
            break
        cursor -= timedelta(days=1)
    return count


def summary(user):
    membership, entries = scope(user)
    prefs = preferences(membership)
    today = local_day(prefs.zone)
    sessions = Practice.objects.filter(enrollment__in=entries, abandoned=False).order_by(
        "-started_at"
    )
    completed = sessions.filter(finished_at__isnull=False)
    days = set(completed.values_list("day", flat=True))
    days.update(
        Recall.objects.filter(evidence__item__attempt__enrollment__in=entries).values_list(
            "day", flat=True
        )
    )
    awards = XPEvent.objects.filter(
        user=user,
        organization=membership.organization,
        origin__in=entries.values("edition__book__origin"),
    )
    days.update(
        t.astimezone(ZoneInfo(prefs.zone)).date()
        for t in awards.filter(rule__in=["lesson", "chapter"]).values_list("created_at", flat=True)
    )
    run = streak(days, today, prefs.rest)
    badges = []
    if completed.exists():
        badges.append("Primeira missão")
    if awards.filter(rule="perfect").exists():
        badges.append("Precisão")
    if awards.filter(rule="course").exists():
        badges.append("Leitor")
    if run >= 30:
        badges.append("30 dias de estudo")
    if completed.filter(mode="investigation").exists():
        badges.append("Investigador")
    if completed.filter(mode="redemption").exists():
        badges.append("De volta à trilha")
    week_start = today - timedelta(days=today.weekday())
    return {
        "editions": [{"id": str(e.edition_id), "title": e.edition.book.title} for e in entries],
        "streak": run,
        "badges": badges,
        "week": sum(d >= week_start for d in days),
        "month": sum(d >= today.replace(day=1) for d in days),
        "daily": completed.filter(mode="daily", day=today).exists(),
        "history": [
            {
                "id": str(row.pk),
                "mode": row.mode,
                "day": row.day,
                "answered": len(row.answers),
                "total": len(row.questions),
                "perfect": sum(a["credit"] == 100 for a in row.answers) if row.day else None,
            }
            for row in sessions[:30]
        ],
    }


def response(session, items):
    finished = bool(session.finished_at)
    if not finished:
        item = items[len(session.answers)]
        return {
            "id": session.pk,
            "mode": session.mode,
            "answered": len(session.answers),
            "total": len(items),
            "started": session.started_at,
            "stem": item["stem"],
            "options": [{"id": o["id"], "text": o["text"]} for o in item["options"]],
        }
    review = []
    best = run = 0
    for answer, item in zip(session.answers, items, strict=False):
        options = item["options"]
        selected = next(o for o in options if o["id"] == answer["id"])
        ideal = next(o for o in options if o["credit"] == 100)
        run = run + 1 if selected["credit"] == 100 else 0
        best = max(best, run)
        review.append({**item, "selected": selected, "ideal": ideal})
    return {
        "id": session.pk,
        "mode": session.mode,
        "review": review,
        "best": best,
        "perfect": sum(r["selected"]["credit"] == 100 for r in review),
        "xp": sum(e.delta for e in session.xpevent_set.all()),
    }


@transaction.atomic
def play(user, data):
    membership, entries = scope(user)
    action = data["action"]
    if action == "start":
        entry = entries.select_for_update(of=("self",)).filter(edition_id=data["edition"]).first()
        if not entry:
            raise not_found_error()
        session = Practice.objects.filter(enrollment=entry, finished_at__isnull=True).first()
        if not session:
            session = Practice.objects.create(
                enrollment=entry,
                mode=data["mode"],
                questions=choose(entry, data["mode"], data.get("size", 5)),
            )
        return response(session, material(session))
    session = (
        Practice.objects.select_for_update(of=("self",))
        .filter(pk=data["session"], enrollment__in=entries, abandoned=False)
        .select_related("enrollment__edition__book")
        .first()
    )
    if not session:
        raise not_found_error()
    if action == "abandon" and not session.finished_at:
        session.abandoned = True
        session.finished_at = timezone.now()
        session.save()
        return {"abandoned": True}
    items = material(session)
    if action == "answer":
        index = data["position"]
        selected = str(data["selected"])
        if index < len(session.answers) and session.answers[index]["id"] == selected:
            return response(session, items)
        if index != len(session.answers) or session.finished_at:
            raise conflict("Atualize o treino para retomar.")
        answer = next((o for o in items[index]["options"] if o["id"] == selected), None)
        if not answer:
            raise ValidationError("Alternativa inválida.")
        session.answers.append({"id": selected, "credit": answer["credit"]})
        misses = sum(a["credit"] < 100 for a in session.answers)
        if len(session.answers) == len(items) or (session.mode == "survival" and misses >= 3):
            session.finished_at = timezone.now()
            session.day = local_day(preferences(membership).zone)
            if session.mode == "daily":
                XPEvent.objects.get_or_create(
                    user=user,
                    organization=membership.organization,
                    origin=session.enrollment.edition.book.origin,
                    rule="daily",
                    source=uuid5(NAMESPACE_URL, "gds:daily:" + session.day.isoformat()),
                    defaults={"practice": session, "delta": 100},
                )
        session.save()
    return response(session, items)
