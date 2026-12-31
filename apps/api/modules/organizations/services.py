import secrets
from datetime import timedelta
from hashlib import sha256

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied

from modules.accounts.models import Membership, Organization, Role, User
from modules.accounts.services import active_memberships, primary_membership
from modules.assessment.attempts.models import Attempt
from modules.assessment.attempts.services import conflict
from modules.catalog.models import Origin
from modules.catalog.services import edition_allowed, enroll, not_found_error, visible_editions
from modules.community.models import Cohort
from modules.exams.guards import active_exams
from modules.progress.models import CourseCompletion

from .aggregate import summarize
from .models import Assignment, Invite


def courses(member):
    origin = Origin.DEMO if member.organization.is_demo else Origin.PRODUCTION
    return [
        e
        for e in visible_editions().filter(book__origin=origin).select_related("collection", "book")
        if edition_allowed(member.user, e)
    ]


def participants(cohort):
    return cohort.members.filter(
        organization=cohort.organization, is_active=True, user__is_active=True
    )


def groups(member):
    qs = Cohort.objects.filter(organization=member.organization)
    return qs if member.role == Role.ADMIN else qs.filter(members=member)


def plans(member):
    return Assignment.objects.filter(
        cohort__in=groups(member),
        owner__organization=member.organization,
        edition__in=courses(member),
    ).select_related("edition__book", "cohort")


def report(plan):
    users = participants(plan.cohort).values_list("user_id", flat=True)
    done = set(
        CourseCompletion.objects.filter(
            enrollment__organization=plan.cohort.organization,
            enrollment__edition=plan.edition,
            enrollment__is_active=True,
            enrollment__user_id__in=users,
        ).values_list("enrollment__user_id", flat=True)
    )
    return summarize({"member": str(pk), "completed": pk in done} for pk in users)


def dashboard(user):
    m = primary_membership(user)
    admin = m.role == Role.ADMIN
    data = {
        "current": m.pk,
        "role": m.get_role_display(),
        "admin": admin,
        "memberships": [
            {"id": row.pk, "name": row.organization.name} for row in active_memberships(user)
        ],
        "groups": [{"id": c.pk, "name": c.name} for c in groups(m)],
        "plans": [
            {
                "id": a.pk,
                "group": a.cohort.name,
                "title": a.edition.book.title,
                "due": a.due,
                "summary": report(a) if admin else None,
                "mine": a.cohort.members.filter(pk=m.pk).exists(),
            }
            for a in plans(m)
        ],
    }
    if admin:
        data["editions"] = [{"id": e.pk, "title": e.book.title} for e in courses(m)]
        data["members"] = [
            {
                "id": p.pk,
                "name": p.user.display_name or p.user.username,
                "role": p.get_role_display(),
                "group": g.pk,
            }
            for g in groups(m)
            for p in participants(g).select_related("user")
        ]
        data["invites"] = [
            {"id": r.pk, "group": r.cohort.name, "expires": r.expires}
            for r in Invite.objects.filter(
                cohort__in=groups(m), closed=False, expires__gt=timezone.now()
            ).select_related("cohort")
        ]
    return data


def select(user, member):
    if (
        Attempt.objects.filter(
            enrollment__user=user, status="in_progress", enrollment__is_active=True
        ).exists()
        or active_exams().filter(enrollment__user=user).exists()
    ):
        raise conflict("Conclua a avaliação antes de mudar de organização.")
    Membership.objects.filter(user=user, preferred=True).update(preferred=False)
    member.preferred = True
    member.save(update_fields=["preferred"])


def digest(token):
    return sha256(token.encode()).hexdigest()


@transaction.atomic
def command(user, d):
    User.objects.select_for_update().get(pk=user.pk)
    m = primary_membership(user)
    if m.pk != d["current"]:
        raise conflict("A organização mudou em outra aba. Recarregue a página.")
    action = d["action"]
    if action == "switch":
        target = active_memberships(user).filter(pk=d["target"]).first()
        if not target:
            raise not_found_error()
        select(user, target)
    elif action == "accept":
        invite = (
            Invite.objects.select_for_update(of=("self",))
            .filter(
                digest=digest(d["token"]),
                closed=False,
                expires__gt=timezone.now(),
                issuer__is_active=True,
                issuer__role=Role.ADMIN,
                issuer__user__is_active=True,
                cohort__organization__is_demo=m.organization.is_demo,
            )
            .first()
        )
        if not invite or invite.issuer.organization_id != invite.cohort.organization_id:
            raise not_found_error()
        member, _ = Membership.objects.get_or_create(
            user=user, organization=invite.cohort.organization
        )
        if not member.is_active:
            raise PermissionDenied()
        select(user, member)
        invite.cohort.members.add(member)
        invite.closed = True
        invite.save(update_fields=["closed"])
    elif action == "enroll":
        plan = plans(m).filter(pk=d["target"], cohort__members=m).first()
        if not plan:
            raise not_found_error()
        enroll(user, plan.edition_id)
    elif m.role != Role.ADMIN:
        raise PermissionDenied()
    elif action == "create":
        org = Organization.objects.create(
            name=d["name"], slug="org-" + secrets.token_hex(12), is_demo=m.organization.is_demo
        )
        select(user, Membership.objects.create(user=user, organization=org, role=Role.ADMIN))
    elif action == "group":
        Cohort.objects.get_or_create(organization=m.organization, name=d["name"])
    elif action == "cancel":
        if not Invite.objects.filter(pk=d["target"], cohort__in=groups(m)).update(closed=True):
            raise not_found_error()
    elif action == "withdraw":
        plan = plans(m).filter(pk=d["target"]).first()
        if not plan:
            raise not_found_error()
        plan.delete()
    else:
        cohort = groups(m).filter(pk=d["group"]).first()
        if not cohort:
            raise not_found_error()
        if action == "invite":
            token = secrets.token_urlsafe(32)
            Invite.objects.create(
                cohort=cohort,
                issuer=m,
                digest=digest(token),
                expires=timezone.now() + timedelta(hours=48),
            )
            return {"token": token}
        if action == "assign":
            if d["edition"] not in {e.pk for e in courses(m)}:
                raise not_found_error()
            Assignment.objects.update_or_create(
                cohort=cohort, edition_id=d["edition"], defaults={"owner": m, "due": d["due"]}
            )
        if action == "remove":
            p = participants(cohort).filter(pk=d["target"], role=Role.STUDENT).first()
            if not p:
                raise not_found_error()
            cohort.members.remove(p)
            if not p.cohorts.filter(organization=m.organization).exists():
                p.is_active = p.preferred = False
                p.save(update_fields=["is_active", "preferred"])
    return {"ok": True}
