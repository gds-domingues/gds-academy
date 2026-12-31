from collections import defaultdict
from datetime import timedelta
from random import SystemRandom
from uuid import uuid4

from django.conf import settings
from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from modules.assessment.attempts.models import Attempt
from modules.assessment.attempts.services import conflict
from modules.catalog.services import not_found_error
from modules.insights.services import observations, scope, skills
from modules.labs.services import recent_scores
from modules.memory.models import Recall
from modules.memory.services import accessible
from modules.questions.services import selectable_versions

from .formats import build_pbq, credit
from .models import Simulation


def bank(entry, policy):
    versions = (
        selectable_versions(edition=entry.edition)
        .filter(family__chapter_id__in=accessible([entry]))
        .order_by("family_id", "-version")
    )
    unique = {}
    for v in versions:
        unique.setdefault(v.family_id, v)
    groups = defaultdict(list)
    for v in unique.values():
        groups[v.difficulty].append(v)
    prior = Simulation.objects.filter(enrollment=entry).order_by("-started").first()
    previous = {q["family"] for q in prior.questions if "family" in q} if prior else set()
    rng = SystemRandom()
    chosen = []
    if not policy["matrix"] or not 1 <= policy["minutes"] <= 240:
        raise conflict("Configuração do simulado inválida.")
    for level, n in policy["matrix"].items():
        pool = groups[level]
        if type(n) is not int or n < 1 or len(pool) < n:
            raise conflict("A matriz exige mais questões elegíveis. Continue na campanha.")
        rng.shuffle(pool)
        pool.sort(key=lambda v: str(v.family_id) in previous)
        for v in pool[:n]:
            options = []
            key = []
            for c in v.choices.all():
                token = str(uuid4())
                options.append({"id": token, "text": c.text})
                if c.score == 100:
                    key.append(token)
            if len(key) != 1:
                raise conflict("Falta uma opção ideal única.")
            rng.shuffle(options)
            chosen.append(
                {
                    "family": str(v.family_id),
                    "version": str(v.pk),
                    "kind": "decision",
                    "stem": v.stem,
                    "options": options,
                    "fields": ["Decisão"],
                    "key": key,
                    "explanation": v.explanation,
                }
            )
    rng.shuffle(chosen)
    return [*chosen, *build_pbq()]


def finish(exam, now):
    if exam.finished:
        return
    scores = [
        credit(q, exam.answers.get(str(i), {}).get("choices", []))
        for i, q in enumerate(exam.questions)
    ]
    n = len(scores)
    exam.result = {
        "earned": sum(scores),
        "possible": 100 * n,
        "ideal": scores.count(100),
        "scores": scores,
        "timely": now < exam.deadline,
    }
    exam.finished = min(now, exam.deadline)
    exam.revision += 1
    exam.save()


@transaction.atomic
def close_expired():
    now = timezone.now()
    expired = (
        Simulation.objects.select_for_update(skip_locked=True)
        .filter(deadline__lte=now, finished__isnull=True)
        .order_by("deadline")[:100]
    )
    for exam in expired:
        finish(exam, now)


def public(exam, now):
    versions = [q["version"] for q in exam.questions if "version" in q]
    entry = exam.enrollment
    if selectable_versions(edition=entry.edition).filter(
        pk__in=versions, family__chapter_id__in=accessible([entry])
    ).count() != len(versions):
        raise not_found_error()
    questions = []
    for q in exam.questions:
        item = {k: q[k] for k in ("kind", "fields", "stem", "options")}
        if exam.finished:
            item.update(key=q["key"], explanation=q["explanation"])
        questions.append(item)
    return {
        "id": exam.pk,
        "now": now,
        "deadline": exam.deadline,
        "finished": exam.finished,
        "revision": exam.revision,
        "questions": questions,
        "answers": exam.answers,
        "result": exam.result,
        "policy": exam.policy,
    }


@transaction.atomic
def command(user, data):
    _, entries = scope(user)
    action = data["action"]
    if action == "start":
        entry = entries.select_for_update(of=("self",)).filter(edition_id=data["edition"]).first()
        if not entry:
            raise not_found_error()
        if Attempt.objects.filter(enrollment=entry, status="in_progress").exists():
            raise conflict("Conclua a prova de capítulo em andamento.")
        exam = (
            Simulation.objects.select_for_update()
            .filter(enrollment=entry, finished__isnull=True)
            .first()
        )
        if not exam:
            blueprint = settings.EXAM_BLUEPRINTS.get(data["blueprint"])
            if not blueprint:
                raise ValidationError("Matriz indisponível.")
            policy = {**blueprint, "version": data["blueprint"]}
            questions = bank(entry, policy)
            now = timezone.now()
            exam = Simulation.objects.create(
                enrollment=entry,
                policy=policy,
                questions=questions,
                started=now,
                deadline=now + timedelta(minutes=policy["minutes"]),
            )
    else:
        exam = (
            Simulation.objects.select_for_update(of=("self",))
            .select_related("enrollment__edition__book")
            .filter(pk=data["id"], enrollment__in=entries)
            .first()
        )
        if not exam:
            raise not_found_error()
    now = timezone.now()
    if (
        exam.finished
        and Simulation.objects.filter(
            enrollment=exam.enrollment, finished__isnull=True, deadline__gt=now
        ).exists()
    ):
        raise conflict("Consulte o histórico após o simulado.")
    if not exam.finished:
        if now >= exam.deadline:
            finish(exam, now)
        elif action in {"save", "finish"}:
            if data["revision"] != exam.revision:
                raise conflict("Outra aba atualizou o simulado. Recarregue para retomar.")
            if action == "finish":
                finish(exam, now)
            else:
                pos = data["position"]
                if pos >= len(exam.questions):
                    raise ValidationError("Questão inválida.")
                q = exam.questions[pos]
                choices = [str(x) for x in data["choices"]]
                allowed = {o["id"] for o in q["options"]}
                if (choices and len(choices) != len(q["fields"])) or (
                    len(set(choices)) != len(choices) or set(choices) - allowed
                ):
                    raise ValidationError("Escolha uma opção distinta por componente.")
                exam.answers[str(pos)] = {"choices": choices, "flagged": data["flagged"]}
                exam.revision += 1
                exam.save()
    return public(exam, now)


def estimate(scores, objectives, reviews, practical, confidence, timely):
    def mean(values):
        return sum(values) / len(values) if values else None

    parts = [
        mean(scores),
        mean(objectives),
        mean(reviews),
        100 - (max(scores) - min(scores)) if len(scores) == 3 else None,
        mean(practical),
        mean(timely),
        mean(confidence),
    ]
    enough = (
        len(scores) == 3
        and len(reviews) >= 10
        and len(confidence) >= 20
        and all(x is not None for x in parts)
    )
    weights = [35, 20, 15, 10, 10, 5, 5]
    total = sum(x * w for x, w in zip(parts, weights, strict=True)) / 100 if enough else None
    return {"parts": parts, "total": total, "preliminary": not enough}


def dashboard(user):
    _, entries = scope(user)
    sessions = (
        Simulation.objects.filter(enrollment__in=entries)
        .select_related("enrollment")
        .defer("questions", "answers")
        .order_by("-started", "-pk")
    )
    history = []
    for exam in sessions[:30]:
        if not exam.finished and exam.deadline <= timezone.now():
            with transaction.atomic():
                exam = Simulation.objects.select_for_update().get(pk=exam.pk)
                finish(exam, timezone.now())
        history.append(
            {
                "id": exam.pk,
                "started": exam.started,
                "finished": exam.finished,
                "edition": exam.enrollment.edition_id,
                "version": exam.policy["version"],
                "earned": exam.result["earned"] if exam.finished else None,
            }
        )
    progress = []
    for entry in entries:
        current = entries.filter(pk=entry.pk)
        recent = [e.result for e in sessions.filter(enrollment=entry, finished__isnull=False)[:3]]
        metrics = skills(current)
        objectives = [s["mean"] for s in metrics] if all(s["sample"] >= 5 for s in metrics) else []
        recalls = Recall.objects.filter(evidence__item__attempt__enrollment=entry)
        evidence = list(observations(current).values_list("credit", "confidence"))
        confidence = [
            100 - abs(credit - level) for credit, level in evidence if level is not None
        ]
        components = estimate(
            [100 * r["earned"] / r["possible"] for r in recent],
            objectives,
            [100 * int(r.credit == 100) for r in recalls],
            recent_scores(entry),
            confidence,
            [100 * int(r["timely"]) for r in recent],
        )
        progress.append(
            {
                "id": entry.edition_id,
                "title": entry.edition.book.title,
                "coverage": len(confidence),
                "observed": len(evidence),
                "reviews": len(recalls),
                "exams": len(recent),
                **components,
            }
        )
    return {"editions": progress, "history": history, "blueprints": settings.EXAM_BLUEPRINTS}
