from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied

from modules.accounts.models import Membership, Role
from modules.assessment.attempts.services import conflict
from modules.catalog.services import not_found_error
from modules.insights.services import scope

from .models import Cohort, Player, Report

ROUNDS = [
    (
        "O horário diverge. Como comparar os relatos?",
        ["Preservar os dois horários e conferir o fuso", "Usar apenas o relato mais recente"],
        0,
    ),
    (
        "Qual evidência deve ser compartilhada no plantão?",
        ["Exportação integral dos contatos", "Resumo sem identificadores e referência restrita"],
        1,
    ),
    (
        "Como encerrar a passagem de turno?",
        [
            "Registrar responsável, pendências e próximo horário",
            "Presumir que o turno seguinte leu tudo",
        ],
        0,
    ),
]
BRIEF = (
    "Plantão Vento · dois registros do mesmo evento, um às 15h UTC e outro às 12h UTC−3. "
    "O segundo contém uma lista privada de contatos. A equipe precisa repassar a "
    "ocorrência às 16h UTC."
)


def season():
    return timezone.now().strftime("%Y-%m")


def rooms(m):
    groups = Cohort.objects.filter(organization=m.organization, members=m)
    return {m.organization_id: "Equipe da organização", **{g.pk: g.name for g in groups}}


def peers(m, entry, room, period):
    members = Membership.objects.filter(
        organization=m.organization, is_active=True, user__is_active=True
    )
    if room != m.organization_id:
        members = members.filter(cohorts__pk=room, cohorts__organization=m.organization)
    return Player.objects.filter(
        room=room,
        season=period,
        enrollment__user_id__in=members.values("user_id"),
        enrollment__edition=entry.edition,
        enrollment__organization=m.organization,
        enrollment__is_active=True,
    )


def dashboard(user):
    m, entries = scope(user)
    return {
        "season": season(),
        "rooms": [{"id": k, "name": v} for k, v in rooms(m).items()],
        "editions": [{"id": e.edition_id, "title": e.edition.book.title} for e in entries],
    }


def state(m, me, group):
    from .ranking import leaderboard

    active = me.active and not me.suspended
    result = {
        "alias": me.alias,
        "active": active,
        "suspended": me.suspended,
        "ranked": me.ranked,
        "stage": len(me.answers),
        "points": me.points,
        "brief": BRIEF,
    }
    if m.role == Role.ADMIN:
        result["flags"] = [
            {"id": r.pk, "alias": r.subject.alias, "reason": r.reason}
            for r in Report.objects.filter(
                subject__in=group, author__in=group, resolved=False
            ).select_related("subject")
        ]
        result["suspensions"] = [
            {"id": p.pk, "alias": p.alias} for p in group.filter(suspended=True)
        ]
    if not active:
        return result
    if len(me.answers) < len(ROUNDS):
        prompt, options, _ = ROUNDS[len(me.answers)]
        result.update(prompt=prompt, options=options)
    muted = set(me.muted.values_list("pk", flat=True))
    players = list(group.filter(active=True, suspended=False).exclude(muted=me))
    visible = [p for p in players if p.pk not in muted]
    result["members"] = [
        {"alias": p.alias, "id": p.pk, "muted": p.pk in muted} for p in players if p.pk != me.pk
    ]
    result["progress"] = sum(len(p.answers) for p in visible)
    result["goal"] = len(ROUNDS) * len(visible)
    result["ranking"] = (
        leaderboard(
            [
                {
                    "alias": p.alias,
                    "points": p.points if len(p.answers) == len(ROUNDS) else 0,
                    "ranked": p.ranked,
                    "active": True,
                    "blocked": False,
                }
                for p in visible
            ]
        )
        if me.ranked
        else []
    )
    return result


@transaction.atomic
def command(user, d):
    m, entries = scope(user)
    room = d["room"]
    if room not in rooms(m):
        raise not_found_error()
    entry = entries.select_for_update(of=("self",)).filter(edition_id=d["edition"]).first()
    if not entry:
        raise not_found_error()
    period = season()
    if d["season"] != period:
        raise conflict("A temporada mudou. Atualize antes de continuar.")
    me, _ = Player.objects.select_for_update().get_or_create(
        enrollment=entry, season=period, room=room
    )
    group = peers(m, entry, room, period)
    action = d["action"]
    if action == "view":
        return state(m, me, group)
    if action == "leave":
        me.active = me.ranked = False
    elif action in {"suspend", "dismiss", "reinstate"}:
        if m.role != Role.ADMIN:
            raise PermissionDenied()
        if action == "reinstate":
            if not group.filter(pk=d["target"], suspended=True).update(suspended=False):
                raise not_found_error()
        else:
            flag = (
                Report.objects.select_for_update()
                .filter(pk=d["target"], author__in=group, subject__in=group, resolved=False)
                .first()
            )
            if not flag:
                raise not_found_error()
            if action == "suspend":
                if flag.subject_id == me.pk:
                    raise PermissionDenied()
                group.filter(pk=flag.subject_id).update(suspended=True, ranked=False, active=False)
            flag.resolved = True
            flag.save()
    elif me.suspended:
        raise PermissionDenied()
    elif action == "join":
        me.active = True
    elif not me.active:
        raise PermissionDenied()
    elif action in {"rank", "unrank"}:
        me.ranked = action == "rank"
    elif action == "play":
        i = d["stage"]
        if i == len(me.answers):
            me.answers.append(d["choice"])
            me.points += 10 * int(d["choice"] == ROUNDS[i][2])
        elif i > len(me.answers) or d["choice"] != me.answers[i]:
            raise conflict("Etapa divergente. Atualize para retomar.")
    else:
        target = (
            group.filter(pk=d["target"], active=True, suspended=False).exclude(pk=me.pk).first()
        )
        if not target:
            raise not_found_error()
        if action == "mute":
            me.muted.add(target)
        elif action == "unmute":
            me.muted.remove(target)
        elif action == "report":
            Report.objects.get_or_create(
                author=me, subject=target, defaults={"reason": d["reason"]}
            )
    me.save(update_fields=["active", "ranked", "points", "answers"])
    return state(m, me, group)
