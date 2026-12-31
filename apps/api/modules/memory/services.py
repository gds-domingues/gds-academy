from collections import Counter, defaultdict
from datetime import timedelta
from uuid import NAMESPACE_URL, uuid5
from zoneinfo import ZoneInfo

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from modules.accounts.models import Membership
from modules.adaptive.planner import plan
from modules.assessment.attempts.models import Attempt
from modules.assessment.attempts.services import conflict
from modules.catalog.models import Chapter
from modules.catalog.services import is_position_unlocked, not_found_error, unlocked_positions
from modules.insights.services import scope, skills
from modules.learning.models import Reading
from modules.questions.services import selectable_versions
from modules.rewards.models import Evidence, XPEvent

from .models import CardNote, Pause, Recall, Schedule

INTERVALS = (1, 3, 7, 14, 30, 60, 90)


def next_stage(stage, rating, credit):
    if credit < 100 or rating == "again":
        return 0
    return min(stage + int(rating == "sure"), len(INTERVALS) - 1)


def local_day(zone):
    return timezone.localdate(timezone=ZoneInfo(zone))


def accessible(entries):
    output = set()
    for entry in entries:
        positions = unlocked_positions(entry)
        for pk, pos in Chapter.objects.filter(edition=entry.edition, is_published=True).values_list(
            "pk", "position"
        ):
            if is_position_unlocked(pos, positions):
                output.add(pk)
    return output


def records(entries, chapters):
    from modules.exams.guards import active_exams

    busy = Attempt.objects.filter(enrollment__in=entries, status="in_progress")
    rows = (
        Evidence.objects.filter(
            item__attempt__enrollment__in=entries,
            item__attempt__status="graded",
            item__attempt__chapter_id__in=chapters,
            item__version__in=selectable_versions(),
        )
        .exclude(item__attempt__chapter_id__in=busy.values("chapter_id"))
        .exclude(item__attempt__enrollment_id__in=active_exams().values("enrollment_id"))
        .select_related("item__version__objective", "item__attempt", "cardnote")
        .prefetch_related("item__version__choices", "recalls")
        .order_by("-observed_at", "pk")
    )
    latest = {}
    misses = Counter()
    for row in rows:
        key = row.item.family_id
        latest.setdefault(key, row)
        misses[key] += int(row.credit < 100)
    return latest.values(), misses


def card(row, misses, zone):
    item = row.item
    version = item.version
    answer = item.answer()
    best = next(c for c in item.choices().values() if c.score == 100)
    history = list(row.recalls.all())
    due = (
        history[-1].due
        if history
        else (row.observed_at.astimezone(ZoneInfo(zone)).date() + timedelta(days=1))
    )
    return {
        "id": str(row.pk),
        "chapter": str(item.attempt.chapter_id),
        "objective": str(version.objective_id),
        "objective_title": version.objective.title,
        "version": version.version,
        "stem": version.stem,
        "credit": row.credit,
        "confidence": row.confidence,
        "source": version.source_section,
        "page": version.source_page_label,
        "selected": answer.text if answer else None,
        "rationale": answer.rationale if answer else "Sem resposta.",
        "ideal": best.text,
        "why": best.rationale,
        "explanation": version.explanation,
        "options": [{"id": token, "text": item.choices()[key].text} for token, key in item.options],
        "blind": row.credit < 100 and row.confidence == 100,
        "uncertain": row.credit == 100 and row.confidence not in {None, 100},
        "misses": misses[item.family_id],
        "cause": getattr(getattr(row, "cardnote", None), "cause", ""),
        "revision": len(history),
        "due": due.isoformat(),
        "history": [
            {"day": r.day, "credit": r.credit, "rating": r.rating, "due": r.due} for r in history
        ],
    }


def suggestions(profile, cards, today, pauses):
    output = []
    for c in cards:
        recurring = c["blind"] and c["misses"] > 1 and not c["revision"]
        if c["due"] > today.isoformat() and not recurring:
            continue
        reason = (
            "Erro recorrente com alta confiança."
            if recurring
            else f"Revisão programada para {c['due']}."
        )
        output.append(
            {
                "source": c["id"],
                "title": c["objective_title"],
                "minutes": 2,
                "reason": reason,
                "priority": 0 if recurring else 1,
                "chapter": c["chapter"],
                "date": c["due"],
            }
        )
    reasons = {
        "priority": ("Média abaixo de 60%. Releia o objetivo.", 2, 15),
        "reinforce": ("Média de 60% a 80%. Reforce com prática.", 3, 10),
        "insufficient": ("Menos de cinco famílias. Explore o objetivo.", 4, 10),
        "strength": ("Média acima de 80%. Avance na campanha.", 5, 5),
    }
    for row in profile:
        reason, rank, minutes = reasons[row["state"]]
        output.append(
            {
                "source": row["chapter"] + "/" + row["objective"],
                "title": row["title"],
                "chapter": row["chapter"],
                "minutes": minutes,
                "priority": rank,
                "date": today.isoformat(),
                "reason": reason,
            }
        )
    active = [s for s in output if s["source"] not in pauses]
    return sorted(active, key=lambda s: (s["priority"], s["date"], s["minutes"], s["source"]))


def overview(user):
    membership, entries = scope(user)
    schedule = Schedule.objects.filter(membership=membership).first() or Schedule(
        membership=membership
    )
    today = local_day(schedule.zone)
    target = schedule.target or today + timedelta(days=90)
    chapters = accessible(entries)
    rows, misses = records(entries, chapters)
    cards = sorted([card(r, misses, schedule.zone) for r in rows], key=lambda c: c["due"])
    studied = set(
        Reading.objects.filter(enrollment__in=entries, completed=True).values_list(
            "lesson__chapter_id", flat=True
        )
    )
    risks = defaultdict(int)
    for c in cards:
        if c["due"] < today.isoformat():
            risks[c["chapter"], c["objective"]] += 1
    allowed = {str(pk) for pk in chapters}
    read = {str(pk) for pk in studied}
    profile = []
    for row in skills(entries):
        if row["chapter"] not in allowed:
            continue
        row["studied"] = row["chapter"] in read
        row["overdue"] = risks[row["chapter"], row["objective"]]
        profile.append(row)
    pauses = (
        {p.source: p.resume for p in schedule.pause_set.all() if not p.resume or p.resume > today}
        if schedule.pk
        else {}
    )
    topics = suggestions(profile, cards, today, pauses)
    history = [r for c in cards for r in c["history"]]
    due = sum(c["due"] <= today.isoformat() for c in cards)
    done = sum(r["day"] == today for r in history)
    return {
        "today": today,
        "zone": schedule.zone,
        "minutes": schedule.minutes,
        "rest": schedule.rest,
        "target": target,
        "focus": schedule.focus,
        "cards": cards,
        "skills": profile,
        "suggestions": topics,
        "pauses": pauses,
        "due": due,
        "done": done,
        "coverage": round(done * 100 / (done + due), 2) if done + due else None,
        "retention": round(sum(r["credit"] == 100 for r in history) * 100 / len(history), 2)
        if history
        else None,
        "calendar": plan(today, target, schedule.minutes, schedule.rest, topics),
    }


@transaction.atomic
def update(user, data):
    membership, entries = scope(user)
    Membership.objects.select_for_update().get(pk=membership.pk)
    schedule, _ = Schedule.objects.get_or_create(membership=membership)
    today = local_day(schedule.zone)
    action = data["action"]
    if action == "configure":
        if data["target"] > local_day(data["zone"]) + timedelta(days=366):
            raise ValidationError("Escolha uma meta dentro dos próximos 366 dias.")
        for field in ("target", "minutes", "zone", "rest", "focus"):
            setattr(schedule, field, data[field])
        schedule.save()
    elif action == "resume":
        schedule.pause_set.all().delete()
    elif action in {"ignore", "postpone"}:
        if not any(s["source"] == data["source"] for s in overview(user)["suggestions"]):
            raise not_found_error()
        if action == "postpone" and data["resume"] <= today:
            raise ValidationError("Escolha um dia futuro.")
        Pause.objects.update_or_create(
            schedule=schedule,
            source=data["source"],
            defaults={"resume": data["resume"] if action == "postpone" else None},
        )
    else:
        rows, misses = records(entries, accessible(entries))
        row = next((r for r in rows if r.pk == data["card"]), None)
        if not row:
            raise not_found_error()
        if action == "note":
            CardNote.objects.update_or_create(evidence=row, defaults={"cause": data["cause"]})
        else:
            history = list(row.recalls.all())
            revision = data["revision"]
            if revision < len(history):
                past = history[revision]
                if past.rating == data["rating"] and past.selected == data["selected"]:
                    return
                raise conflict("Cartão já respondido. Atualize a fila.")
            if (
                revision != len(history)
                or card(row, misses, schedule.zone)["due"] > today.isoformat()
            ):
                raise conflict("Aguarde a data de revisão.")
            key = dict(row.item.options).get(str(data["selected"]))
            if not key:
                raise ValidationError("Escolha uma alternativa deste cartão.")
            credit = row.item.choices()[key].score
            stage = next_stage(history[-1].stage if history else 0, data["rating"], credit)
            Recall.objects.create(
                evidence=row,
                revision=revision,
                rating=data["rating"],
                selected=data["selected"],
                credit=credit,
                stage=stage,
                day=today,
                due=today + timedelta(days=INTERVALS[stage]),
            )

            def grant(rule, source, amount):
                XPEvent.objects.get_or_create(
                    user=user,
                    organization=membership.organization,
                    origin=row.item.version.origin,
                    rule=rule,
                    source=source,
                    defaults={"result": row.item.attempt.result, "delta": amount},
                )

            if row.credit < 100 and credit == 100:
                grant("recovery", row.pk, 30)
            if all(
                r.pk == row.pk or card(r, misses, schedule.zone)["due"] > today.isoformat()
                for r in rows
            ):
                grant("recall", uuid5(NAMESPACE_URL, "gds:recall:" + today.isoformat()), 50)
