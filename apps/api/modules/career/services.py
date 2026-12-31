from django.core import signing
from django.db import transaction
from django.db.models import Sum
from django.utils import timezone

from modules.accounts.services import active_memberships
from modules.assessment.attempts.services import conflict
from modules.assessment.grading.models import Result
from modules.catalog.services import not_found_error
from modules.insights.models import ActiveTime
from modules.insights.services import authorized_entries, scope
from modules.labs.cases import CASES
from modules.labs.models import LabRun

from .models import Grant

SKILLS = {
    "login": "Correlacionar eventos de identidade",
    "message": "Avaliar comunicações suspeitas",
    "access": "Definir acessos temporários",
    "recovery": "Validar a recuperação de um serviço",
    "vendor": "Documentar riscos e controles de terceiros",
}
TRACKS = {
    "Analista de SOC": ["login", "message"],
    "Engenharia de segurança": ["access", "recovery"],
    "Segurança em nuvem": ["access", "vendor", "recovery"],
    "Análise forense": ["login", "recovery"],
    "AppSec": ["access", "message"],
    "Arquitetura de segurança": ["recovery", "access", "vendor"],
    "Governança": ["vendor", "access"],
    "Gestão de riscos": ["vendor", "recovery"],
}


def completions(entries):
    return Result.objects.filter(
        attempt__enrollment__in=entries, attempt__status="graded", passed=True, completed=True
    ).order_by("-created_at")


def approved(entries):
    return LabRun.objects.filter(
        enrollment__in=entries, score__gt=80, finished__isnull=False
    ).order_by("-finished")


def describe(g):
    return {
        "id": g.pk,
        "code": g.code,
        "private": g.private,
        "public": g.public,
        "issued": g.issued,
        "lab": g.lab_id,
        "edition": g.enrollment.edition_id,
    }


def dashboard(user):
    _, entries = scope(user)
    done = set(completions(entries).values_list("attempt__enrollment_id", flat=True))
    labs = approved(entries).select_related("enrollment")
    return {
        "editions": [
            {"id": e.edition_id, "title": e.edition.book.title, "complete": e.pk in done}
            for e in entries
        ],
        "labs": [
            {
                "id": r.pk,
                "edition": r.enrollment.edition_id,
                "scenario": r.scenario,
                "title": CASES[r.scenario]["title"],
                "score": r.score,
                "date": r.finished,
            }
            for r in labs
        ],
        "tracks": TRACKS,
        "skills": {
            key: {"name": name, "activity": CASES[key]["title"]} for key, name in SKILLS.items()
        },
        "grants": [
            describe(g)
            for g in Grant.objects.filter(enrollment__in=entries, revoked=None)
            .select_related("enrollment")
            .order_by("-issued")
        ],
    }


def snapshots(entry, lab, name):
    public = {"demo": entry.organization.is_demo}
    if lab:
        public.update(
            kind="portfolio",
            activity=CASES[lab.scenario]["title"],
            skill=SKILLS[lab.scenario],
            outcome="Prática concluída acima de 80 pontos",
            evidence=[d["label"] for d in lab.report["details"] if d["points"]],
        )
        return public, {}
    result = completions([entry]).first()
    if not result or not name:
        raise conflict("Conclua a edição e escolha o nome para o certificado.")
    seconds = ActiveTime.objects.filter(
        item__attempt__enrollment=entry, item__attempt__status="graded"
    ).aggregate(total=Sum("seconds"))["total"]
    cases = sorted(set(approved([entry]).values_list("scenario", flat=True)))
    public.update(kind="certificate", outcome="Conclusão interna verificada")
    private = {
        "name": name,
        "course": entry.edition.book.title,
        "seconds": seconds,
        "earned": result.earned,
        "possible": result.possible,
        "skills": [SKILLS[k] for k in cases],
        "labs": [CASES[k]["title"] for k in cases],
    }
    return public, private


@transaction.atomic
def command(user, data):
    _, entries = scope(user)
    if data["action"] == "revoke":
        grant = (
            Grant.objects.select_for_update().filter(enrollment__in=entries, pk=data["id"]).first()
        )
        if not grant:
            raise not_found_error()
        if not grant.revoked:
            grant.revoked = timezone.now()
            grant.save(update_fields=["revoked"])
        return {"revoked": True}
    entry = entries.select_for_update(of=("self",)).filter(edition_id=data["edition"]).first()
    if not entry:
        raise not_found_error()
    lab = None
    if data.get("lab"):
        lab = approved([entry]).filter(pk=data["lab"]).first()
        if not lab:
            raise not_found_error()
    prior = Grant.objects.filter(enrollment=entry, lab=lab)
    if current := prior.filter(revoked=None).first():
        return {"grant": describe(current)}
    public, private = snapshots(entry, lab, data.get("name"))
    payload = {
        "enrollment": str(entry.pk),
        "lab": str(data.get("lab")),
        "public": public,
        "private": private,
        "generation": prior.count(),
    }
    salt = "career.preview.v1"
    if data["action"] == "preview":
        return {"public": public, "private": private, "preview": signing.dumps(payload, salt=salt)}
    try:
        if signing.loads(data["preview"], salt=salt, max_age=600) != payload:
            raise signing.BadSignature()
    except signing.BadSignature as exc:
        raise conflict("Dados alterados ou prévia vencida. Confira a prévia novamente.") from exc
    grant = Grant.objects.create(enrollment=entry, lab=lab, public=public, private=private)
    return {"grant": describe(grant)}


def verify(code):
    grant = (
        Grant.objects.filter(code=code, revoked=None, enrollment__user__is_active=True)
        .select_related("enrollment__user")
        .first()
    )
    if not grant:
        raise not_found_error()
    member = (
        active_memberships(grant.enrollment.user)
        .filter(organization_id=grant.enrollment.organization_id)
        .first()
    )
    if not member or not authorized_entries(member).filter(pk=grant.enrollment_id).exists():
        raise not_found_error()
    return {**grant.public, "date": grant.issued.date()}
