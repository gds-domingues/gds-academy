from collections import defaultdict
from datetime import timedelta
from zoneinfo import ZoneInfo

from django.utils import timezone
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from modules.accounts.serializers import ERROR_RESPONSES
from modules.catalog.models import ChapterObjective
from modules.content.services import lessons_for_chapter
from modules.labs.models import LabRun
from modules.labs.services import OBJECTIVES
from modules.learning.models import Reading
from modules.memory.models import Recall
from modules.memory.services import accessible
from modules.questions.services import selectable_versions
from modules.rewards.models import Evidence
from modules.rewards.practice import preferences

from .services import scope, summarize


def grade_level(rows, read):
    if not read:
        return 0
    if not rows:
        return 1
    latest = {}
    for r in rows:
        latest.setdefault(r.item.family_id, r)
    n = len(latest)
    total = sum(r.credit for r in latest.values())
    if n < 5:
        return 2
    if total < 60 * n:
        return 3
    if total <= 80 * n:
        return 4
    sessions = {r.item.attempt_id for r in latest.values()}
    return 6 if total >= 90 * n and len(sessions) >= 2 else 5


def applied(rows, read, dates, cutoff):
    high = 0
    for date in dates:
        prior = [r for r in rows if r.observed_at <= date]
        if grade_level([r for r in prior if r.observed_at >= date - timedelta(days=90)], read) < 6:
            continue
        high = 7
        seen = {r.item.family_id for r in prior}
        fresh = {}
        for r in reversed(rows):
            if r.observed_at > date and r.item.family_id not in seen:
                fresh.setdefault(r.item.family_id, r.credit)
                if len(fresh) >= 5 and sum(fresh.values()) >= 90 * len(fresh):
                    high = 8
                    break
        if high == 8:
            break
    level = grade_level([r for r in rows if r.observed_at >= cutoff], read)
    return (max(level, high) if level == 6 else level), max(high, peak(rows, read))


def peak(rows, read):
    if not read or not rows:
        return int(read)
    history = []
    high = 1
    for i, r in enumerate(reversed(rows)):
        history.append(r)
        if i + 1 == len(rows) or rows[-i - 2].item.attempt_id != r.item.attempt_id:
            oldest = r.observed_at - timedelta(days=90)
            history = [h for h in history if h.observed_at >= oldest]
            high = max(high, grade_level(history[::-1], True))
    return high


def period_key(day, period):
    if period == "week":
        day -= timedelta(days=day.weekday())
    if period in {"month", "year"}:
        day = day.replace(day=1)
    if period == "year":
        day = day.replace(month=1)
    return day.isoformat()


def measurement(rows, recalls):
    attempts = {r.item.attempt_id: r.item.attempt for r in rows}
    times = [r.item.activetime.seconds for r in rows if hasattr(r.item, "activetime")]
    return {
        "attempts": len(attempts),
        "failed": sum(not a.result.passed for a in attempts.values()),
        "responses": len(rows),
        "families": len({r.item.family_id for r in rows}),
        "mean": round(sum(r.credit for r in rows) / len(rows), 2) if rows else None,
        "ideal": sum(r.credit == 100 for r in rows),
        "guesses": sum(r.confidence == 20 for r in rows),
        "confident_errors": sum(r.credit < 100 and r.confidence == 100 for r in rows),
        "partial": sum(0 < r.credit < 100 for r in rows),
        "zero": sum(r.credit == 0 for r in rows),
        "seconds": sum(times) if times else None,
        "timed": len(times),
        "recalls": len(recalls),
        "retention": round(100 * sum(r.credit == 100 for r in recalls) / len(recalls), 2)
        if recalls
        else None,
        "change": round(sum(r.credit - r.evidence.credit for r in recalls) / len(recalls), 2)
        if recalls
        else None,
        "sources": [str(i) for i in attempts],
    }


def intelligence(user, period="week", edition=None, objective=None):
    membership, all_entries = scope(user)
    entries = all_entries.filter(edition_id=edition) if edition else all_entries
    zone = ZoneInfo(preferences(membership).zone)
    allowed = accessible(entries)
    now = timezone.now()
    cutoff = now - timedelta(days=90)
    rows = (
        Evidence.objects.filter(
            item__attempt__enrollment__in=entries,
            item__attempt__chapter_id__in=allowed,
            item__attempt__status="graded",
            item__version__in=selectable_versions(),
        )
        .select_related("item__attempt__result", "item__version", "item__activetime")
        .order_by("-observed_at", "item_id")
    )
    links = (
        ChapterObjective.objects.filter(chapter_id__in=allowed)
        .select_related("chapter__edition__book", "objective")
        .order_by("chapter__edition_id", "chapter__position", "position")
    )
    if objective:
        rows = rows.filter(item__version__objective_id=objective)
        links = links.filter(objective_id=objective)
    reviews = list(Recall.objects.filter(evidence__in=rows).select_related("evidence"))
    due = {review.evidence_id: review.due for review in reviews}
    today = now.astimezone(zone).date()
    groups = defaultdict(list)
    periods = defaultdict(list)
    recall_periods = defaultdict(list)
    for r in rows:
        groups[r.item.attempt.chapter_id, r.item.version.objective_id].append(r)
        periods[period_key(r.observed_at.astimezone(zone).date(), period)].append(r)
    for review in reviews:
        recall_periods[period_key(review.day, period)].append(review)
    read = set(
        Reading.objects.filter(enrollment__in=entries, completed=True).values_list(
            "lesson_id", flat=True
        )
    )
    labs = defaultdict(list)
    for lab in LabRun.objects.filter(enrollment__in=entries, score__gt=80).select_related(
        "enrollment"
    ):
        labs[lab.enrollment.edition_id, lab.scenario].append(lab.finished)
    lessons = {}
    nodes = []
    for link in links:
        chapter = link.chapter
        if link.objective.origin != chapter.edition.book.origin:
            continue
        if chapter.pk not in lessons:
            lessons[chapter.pk] = [
                {"id": str(lesson.pk), "title": lesson.title, "read": lesson.pk in read}
                for lesson in lessons_for_chapter(chapter)
            ]
        seen = any(lesson["read"] for lesson in lessons[chapter.pk])
        events = groups[chapter.pk, link.objective_id]
        current = [r for r in events if r.observed_at >= cutoff]
        sums = summarize(current)
        case = (
            OBJECTIVES.get(link.objective.code) if chapter.edition.book.origin == "demo" else None
        )
        level, high = applied(events, seen, labs[chapter.edition_id, case], cutoff)
        latest = {r.item.family_id: r for r in reversed(events)}
        pending = sum(
            due.get(r.pk, r.observed_at.astimezone(zone).date() + timedelta(days=1)) <= today
            for r in latest.values()
        )
        nodes.append(
            {
                "edition": str(chapter.edition_id),
                "book": chapter.edition.book.title,
                "chapter": str(chapter.pk),
                "position": chapter.position,
                "chapter_title": chapter.title,
                "objective": str(link.objective_id),
                "title": link.objective.title,
                "code": link.objective.code,
                "description": link.objective.description,
                "lessons": lessons[chapter.pk],
                "level": level,
                "highest": high,
                "lab": case,
                "state": sums["state"],
                "sample": sums["sample"],
                "due": pending,
                "mean": sums["mean"],
                "precision": sums["precision"],
                "trend": sums["trend"],
                "sources": list(dict.fromkeys(str(r.item.attempt_id) for r in current)),
                "seconds": measurement(current, [])["seconds"],
            }
        )
    return {
        "editions": [{"id": str(e.edition_id), "title": e.edition.book.title} for e in all_entries],
        "period": period,
        "zone": str(zone),
        "totals": measurement(rows, reviews),
        "nodes": nodes,
        "series": [
            {"date": d, **measurement(periods[d], recall_periods[d])}
            for d in sorted(periods.keys() | recall_periods.keys())
        ],
    }


class IntelligenceFilterSerializer(serializers.Serializer):
    period = serializers.ChoiceField(choices=["day", "week", "month", "year"], required=False)
    edition = serializers.UUIDField(required=False)
    objective = serializers.UUIDField(required=False)


class IntelligenceSerializer(serializers.Serializer):
    result = serializers.DictField()


class IntelligenceView(APIView):
    @extend_schema(
        operation_id="intelligence",
        parameters=[IntelligenceFilterSerializer],
        responses={200: IntelligenceSerializer, **ERROR_RESPONSES},
    )
    def get(self, request):
        params = IntelligenceFilterSerializer(data=request.query_params)
        params.is_valid(raise_exception=True)
        return Response({"result": intelligence(request.user, **params.validated_data)})
