from collections import Counter, defaultdict
from datetime import timedelta

from django.db.models import Count, Q
from django.utils import timezone

from modules.accounts.policies import demo_mode_enabled
from modules.accounts.services import primary_membership
from modules.assessment.attempts.models import Attempt
from modules.catalog.models import ChapterObjective, Enrollment, Origin
from modules.catalog.services import not_found_error, visible_editions
from modules.rewards.models import Evidence, XPEvent
from modules.rewards.services import balance


def scope(user, edition=None):
    membership = primary_membership(user)
    return membership, authorized_entries(membership, edition)


def authorized_entries(membership, edition=None):
    entries = Enrollment.objects.filter(
        user_id=membership.user_id,
        organization_id=membership.organization_id,
        is_active=True,
        edition__in=visible_editions(),
    ).select_related("edition__book")
    origin = (
        Origin.DEMO
        if membership.organization.is_demo and demo_mode_enabled()
        else Origin.PRODUCTION
    )
    entries = entries.filter(edition__book__origin=origin).filter(
        Q(edition__collection__isnull=True)
        | Q(
            edition__collection__organization_id=membership.organization_id,
            edition__collection__can_process=True,
            edition__collection__can_display=True,
            edition__collection__can_adapt=True,
        )
    )
    if edition:
        entries = entries.filter(edition_id=edition)
        if not entries.exists():
            raise not_found_error()
    return entries


def classification(n, total):
    if n < 5:
        return "insufficient"
    if total < 60 * n:
        return "priority"
    if total <= 80 * n:
        return "reinforce"
    return "strength"


def summarize(rows):
    # Observações mais recentes primeiro. Cada família tem peso único na média.
    latest = {}
    for row in rows:
        latest.setdefault(row.item.family_id, row)
    n = len(latest)
    total = sum(row.credit for row in latest.values())
    perfect = sum(row.credit == 100 for row in latest.values())
    confidence = Counter({key: 0 for key in ("certain", "between", "low", "guess", "unknown")})
    blinds = 0
    for row in latest.values():
        c = row.confidence
        label = (
            "unknown"
            if c is None
            else "certain"
            if c == 100
            else "between"
            if c >= 75
            else "low"
            if c >= 50
            else "guess"
        )
        confidence[label] += 1
        blinds += int(c == 100 and row.credit != 100)
    newest = list(latest.values())
    trend = None
    if n >= 10:
        mid = n // 2
        trend = round(
            sum(r.credit for r in newest[:mid]) / mid
            - sum(r.credit for r in newest[mid:]) / (n - mid),
            2,
        )
    return {
        "sample": n,
        "mean": round(total / n, 2) if n else None,
        "perfect": perfect,
        "precision": round(100 * perfect / n, 2) if n else None,
        "state": classification(n, total),
        "confidence": dict(confidence),
        "blind_spots": blinds,
        "trend": trend,
        "from_date": rows[-1].observed_at if rows else None,
        "to_date": rows[0].observed_at if rows else None,
    }


def observations(entries):
    return (
        Evidence.objects.filter(
            item__attempt__enrollment__in=entries,
            item__attempt__status="graded",
            item__attempt__chapter__is_published=True,
            observed_at__gte=timezone.now() - timedelta(days=90),
        )
        .select_related("item__version", "item__attempt__chapter")
        .only(
            "credit",
            "confidence",
            "observed_at",
            "item__family_id",
            "item__version__objective_id",
            "item__attempt__chapter__title",
            "item__attempt__chapter__edition_id",
        )
        .order_by("-observed_at", "item_id")
    )


def skills(entries):
    groups = defaultdict(list)
    for row in observations(entries):
        item = row.item
        groups[item.attempt.chapter_id, item.version.objective_id].append(row)
    links = (
        ChapterObjective.objects.filter(
            chapter__edition_id__in=entries.values("edition_id"), chapter__is_published=True
        )
        .select_related("chapter__edition__book", "objective")
        .order_by("chapter__edition_id", "chapter__position", "position")
    )
    output = []
    for link in links:
        chapter = link.chapter
        if link.objective.origin != chapter.edition.book.origin:
            continue
        output.append(
            {
                "edition": str(chapter.edition_id),
                "chapter": str(chapter.pk),
                "objective": str(link.objective_id),
                "code": link.objective.code,
                "title": link.objective.title,
                **summarize(groups[chapter.pk, link.objective_id]),
            }
        )
    return output


def recommendations(entries):
    suggestions = []
    priority = {"blind": 0, "priority": 1, "reinforce": 2, "insufficient": 3, "strength": 4}
    for row in skills(entries):
        if not row["sample"]:
            continue
        action = "blind" if row["blind_spots"] and row["sample"] >= 5 else row["state"]
        reason = {
            "blind": f"Decisões com certeza e crédito abaixo de 100 — {row['blind_spots']}.",
            "priority": "Média abaixo de 60%. Releia a seção e revise as decisões.",
            "reinforce": "Média entre 60% e 80%. Pratique os pontos que faltaram.",
            "insufficient": "Pratique mais famílias antes de avaliar o domínio.",
            "strength": "Média acima de 80%. Continue a trilha e revisite o objetivo mais tarde.",
        }[action]
        suggestions.append({**row, "action": action, "reason": reason})
    return sorted(suggestions, key=lambda r: (priority[r["action"]], r["mean"], r["code"]))


def graded_attempts(entries):
    return (
        Attempt.objects.filter(enrollment__in=entries, status="graded", chapter__is_published=True)
        .select_related("chapter", "result")
        .defer("policy", "selection")
        .order_by("-finished_at", "pk")
    )


def history_rows(attempts):
    return [
        {
            "id": str(a.pk),
            "edition": str(a.chapter.edition_id),
            "chapter": str(a.chapter_id),
            "title": a.chapter.title,
            "finished_at": a.finished_at,
            "earned": a.result.earned,
            "possible": a.result.possible,
            "perfect": a.result.perfect_count,
            "passed": a.result.passed,
        }
        for a in attempts
    ]


def dashboard(user, membership, entries):
    attempts = graded_attempts(entries)
    totals = attempts.aggregate(
        attempts=Count("pk"), passed=Count("pk", filter=Q(result__passed=True))
    )
    groups = defaultdict(list)
    for row in observations(entries):
        groups[row.item.attempt.chapter_id].append(row)
    chapters = [
        {
            "chapter": str(key),
            "title": rows[0].item.attempt.chapter.title,
            "edition": str(rows[0].item.attempt.chapter.edition_id),
            **summarize(rows),
        }
        for key, rows in groups.items()
    ]
    origin = (
        Origin.DEMO
        if membership.organization.is_demo and demo_mode_enabled()
        else Origin.PRODUCTION
    )
    return {
        "origin": origin,
        **balance(user, membership, origin),
        **totals,
        "recent": history_rows(attempts[:10]),
        "chapters": chapters,
    }


def ledger(entries):
    return (
        XPEvent.objects.filter(
            Q(result__attempt__enrollment__in=entries)
            | Q(reading__enrollment__in=entries)
            | Q(practice__enrollment__in=entries)
            | Q(lab__enrollment__in=entries)
        )
        .order_by("-created_at", "-pk")
        .values("rule", "delta", "version", "created_at", "result_id")
    )
