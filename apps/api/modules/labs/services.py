from uuid import NAMESPACE_URL, uuid5

from django.db import transaction
from django.utils import timezone

from modules.assessment.attempts.services import conflict
from modules.catalog.services import not_found_error
from modules.insights.services import scope
from modules.rewards.models import XPEvent

from .cases import CASES, CRITERIA, case_for
from .models import LabRun

OBJECTIVES = {
    "DEMO-A1": "login",
    "DEMO-A2": "access",
    "DEMO-A3": "vendor",
    "DEMO-B1": "login",
    "DEMO-B2": "message",
    "DEMO-B3": "recovery",
}


def recent_scores(entry):
    latest = {}
    for scenario, score in (
        LabRun.objects.filter(enrollment=entry, finished__isnull=False)
        .order_by("-finished")
        .values_list("scenario", "score")
    ):
        latest.setdefault(scenario, score)
    return list(latest.values())


def dashboard(user):
    _, entries = scope(user)
    return {
        "editions": [{"id": e.edition_id, "title": e.edition.book.title} for e in entries],
        "cases": [
            {"key": key, "title": v["title"], "brief": v["brief"]} for key, v in CASES.items()
        ],
        "reports": list(
            LabRun.objects.filter(enrollment__in=entries, finished__isnull=False)
            .order_by("-finished")
            .values("id", "scenario", "variant", "score", "finished", "enrollment__edition_id")[:50]
        ),
    }


def steps(run):
    for i, (label, weight, prompt) in enumerate(CRITERIA):
        good, bad, why = case_for(run)["steps"][i]
        correct = (run.pk.int >> i) & 1
        yield (
            {
                "label": label,
                "weight": weight,
                "prompt": prompt,
                "options": [bad, good] if correct else [good, bad],
            },
            correct,
            why,
        )


def present(run):
    data = {k: v for k, v in case_for(run).items() if k != "steps"}
    return {
        **data,
        "id": run.pk,
        "revision": run.revision,
        "choices": run.choices,
        "steps": [step for step, _, _ in steps(run)],
        "report": run.report or None,
    }


def grade(run):
    details = []
    for choice, (step, correct, why) in zip(run.choices, steps(run), strict=True):
        points = step["weight"] if choice == correct else 0
        details.append(
            {
                "label": step["label"],
                "decision": step["options"][choice],
                "points": points,
                "weight": step["weight"],
                "reason": why,
            }
        )
    run.score = sum(d["points"] for d in details)
    run.finished = timezone.now()
    case = case_for(run)
    run.report = {
        "title": case["title"],
        "version": run.version,
        "asset": case["asset"],
        "timeline": case["timeline"],
        "inbox": case["inbox"],
        "panel": case["panel"],
        "score": run.score,
        "details": details,
        "passed": run.score > 80,
    }
    if run.score > 80:
        entry = run.enrollment
        XPEvent.objects.get_or_create(
            user_id=entry.user_id,
            organization_id=entry.organization_id,
            origin=entry.edition.book.origin,
            rule="lab",
            source=uuid5(NAMESPACE_URL, "gds:lab:" + run.scenario),
            defaults={"lab": run, "delta": 750},
        )


@transaction.atomic
def command(user, data):
    _, entries = scope(user)
    action = data["action"]
    if action == "start":
        entry = entries.select_for_update(of=("self",)).filter(edition_id=data["edition"]).first()
        if not entry:
            raise not_found_error()
        run, _ = LabRun.objects.get_or_create(
            enrollment=entry,
            scenario=data["scenario"],
            variant=data.get("variant", "") if data["scenario"] == "login" else "",
            finished=None,
        )
        return present(run)
    run = (
        LabRun.objects.select_for_update(of=("self",))
        .filter(pk=data["id"], enrollment__in=entries)
        .first()
    )
    if not run:
        raise not_found_error()
    if action == "open" or (action == "finish" and run.finished):
        return present(run)
    if run.finished or run.revision != data["revision"]:
        raise conflict("O caso mudou. Reabra para conferir as escolhas salvas.")
    if action == "choose":
        i = data["step"]
        if i > len(run.choices):
            raise conflict("Complete primeiro a etapa anterior.")
        run.choices[i : i + 1] = [data["choice"]]
    else:
        if len(run.choices) != len(CRITERIA):
            raise conflict("Complete as seis etapas antes de avaliar.")
        grade(run)
    run.revision += 1
    run.save()
    return present(run)
