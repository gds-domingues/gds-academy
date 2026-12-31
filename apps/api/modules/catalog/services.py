"""Serviços transacionais do catálogo: visibilidade, matrícula e bloqueios."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any
from uuid import UUID

from django.db import IntegrityError, transaction
from django.db.models import Prefetch, QuerySet
from rest_framework import status

from base.exceptions import APIError
from modules.accounts.models import Membership, User
from modules.accounts.policies import demo_mode_enabled
from modules.accounts.services import primary_membership

from .models import (
    Book,
    Chapter,
    ChapterObjective,
    ChapterUnlock,
    Course,
    CourseEdition,
    Edition,
    Enrollment,
    Origin,
)


def not_found_error() -> APIError:
    return APIError(
        code="not_found",
        message="Recurso não encontrado.",
        status_code=status.HTTP_404_NOT_FOUND,
    )


def enrollment_required_error() -> APIError:
    return APIError(
        code="enrollment_required",
        message="Matrícula necessária para acessar este conteúdo.",
        status_code=status.HTTP_403_FORBIDDEN,
    )


def chapter_locked_error() -> APIError:
    return APIError(
        code="chapter_locked",
        message="Capítulo bloqueado.",
        fields={"chapter": ["Conclua o capítulo anterior para desbloquear."]},
        status_code=status.HTTP_403_FORBIDDEN,
    )


@dataclass(frozen=True)
class ChapterView:
    chapter: Chapter
    unlocked: bool


def visible_courses() -> QuerySet[Course]:
    queryset = Course.objects.filter(is_published=True)
    if not demo_mode_enabled():
        queryset = queryset.exclude(origin=Origin.DEMO)
    return queryset


def visible_editions() -> QuerySet[Edition]:
    queryset = Edition.objects.filter(is_published=True, book__is_published=True)
    if not demo_mode_enabled():
        queryset = queryset.exclude(book__origin=Origin.DEMO)
    return queryset


def visible_course_editions(course_ids: list[UUID]) -> QuerySet[CourseEdition]:
    queryset = CourseEdition.objects.filter(
        course_id__in=course_ids,
        course__is_published=True,
        edition__is_published=True,
        edition__book__is_published=True,
    ).select_related("edition__book")
    if not demo_mode_enabled():
        queryset = queryset.exclude(course__origin=Origin.DEMO).exclude(
            edition__book__origin=Origin.DEMO
        )
    return queryset.order_by("course_id", "position", "id")


def get_visible_edition(edition_id: UUID) -> Edition:
    edition = visible_editions().select_related("book").filter(pk=edition_id).first()
    if edition is None:
        raise not_found_error()
    return edition


def get_visible_chapter(chapter_id: UUID) -> Chapter:
    queryset = Chapter.objects.filter(
        is_published=True,
        edition__is_published=True,
        edition__book__is_published=True,
    )
    if not demo_mode_enabled():
        queryset = queryset.exclude(edition__book__origin=Origin.DEMO)
    chapter = queryset.select_related("edition__book").filter(pk=chapter_id).first()
    if chapter is None:
        raise not_found_error()
    return chapter


def edition_allowed(user: User, edition: Edition) -> bool:
    owner = getattr(edition, "collection", None)
    return owner is None or (
        owner.organization_id == primary_membership(user).organization_id
        and owner.can_process
        and owner.can_display
        and owner.can_adapt
    )


def active_enrollment(user: User, edition: Edition) -> Enrollment | None:
    """Matrícula ativa do próprio usuário, com vínculo ativo na organização."""

    if not edition_allowed(user, edition):
        return None
    return (
        Enrollment.objects.filter(
            user=user,
            edition=edition,
            organization_id=primary_membership(user).organization_id,
            is_active=True,
            organization__memberships__user=user,
            organization__memberships__is_active=True,
        )
        .select_related("organization", "edition__book")
        .order_by("created_at", "id")
        .first()
    )


def enroll(user: User, edition_id: UUID) -> tuple[Enrollment, bool]:
    """Cria ou retoma matrícula ativa; colisão de unicidade não duplica efeitos."""

    edition = get_visible_edition(edition_id)
    if not edition_allowed(user, edition):
        raise not_found_error()
    membership = primary_membership(user)
    existing = active_enrollment(user, edition)
    if existing is not None:
        return existing, False

    try:
        with transaction.atomic():
            enrollment = Enrollment.objects.create(
                organization_id=membership.organization_id,
                user=user,
                edition=edition,
                is_active=True,
            )
    except IntegrityError:
        existing = active_enrollment(user, edition)
        if existing is None:
            raise
        return existing, False
    return enrollment, True


def unlocked_positions(enrollment: Enrollment) -> set[int]:
    return set(
        ChapterUnlock.objects.filter(
            enrollment=enrollment,
            organization_id=enrollment.organization_id,
            chapter__edition_id=enrollment.edition_id,
        ).values_list("chapter__position", flat=True)
    )


def is_position_unlocked(position: int, positions: set[int]) -> bool:
    """Posição 1 é livre; as seguintes exigem cadeia contínua de desbloqueios."""

    if position <= 1:
        return True
    return all(required in positions for required in range(2, position + 1))


def chapter_is_unlocked(enrollment: Enrollment, chapter: Chapter) -> bool:
    if chapter.edition_id != enrollment.edition_id:
        return False
    return is_position_unlocked(chapter.position, unlocked_positions(enrollment))


def published_chapters(edition: Edition) -> QuerySet[Chapter]:
    return (
        Chapter.objects.filter(edition=edition, is_published=True)
        .select_related("edition__book")
        .prefetch_related(
            Prefetch(
                "chapter_objectives",
                queryset=ChapterObjective.objects.select_related("objective").order_by(
                    "position", "id"
                ),
            )
        )
        .order_by("position", "id")
    )


def chapters_for_user(user: User, edition_id: UUID) -> list[ChapterView]:
    edition = get_visible_edition(edition_id)
    enrollment = active_enrollment(user, edition)
    if enrollment is None:
        raise enrollment_required_error()
    positions = unlocked_positions(enrollment)
    return [
        ChapterView(chapter=chapter, unlocked=is_position_unlocked(chapter.position, positions))
        for chapter in published_chapters(edition)
    ]


def require_chapter_access(user: User, chapter: Chapter) -> Enrollment:
    """Matrícula ativa e desbloqueio são conferidos no servidor a cada consulta."""

    enrollment = active_enrollment(user, chapter.edition)
    if enrollment is None:
        raise enrollment_required_error()
    if not is_position_unlocked(chapter.position, unlocked_positions(enrollment)):
        raise chapter_locked_error()
    return enrollment


def objectives_payload(chapter: Chapter) -> list[dict[str, Any]]:
    origin = chapter.edition.book.origin
    return [
        {
            "id": link.objective.pk,
            "code": link.objective.code,
            "title": link.objective.title,
            "description": link.objective.description,
        }
        for link in chapter.chapter_objectives.all()
        if link.objective.origin == origin
    ]


def chapter_summary_payload(chapter: Chapter, *, unlocked: bool) -> dict[str, Any]:
    return {
        "id": chapter.pk,
        "position": chapter.position,
        "title": chapter.title,
        "summary": chapter.summary,
        "locked": not unlocked,
        "accessible": unlocked,
        "objectives": objectives_payload(chapter),
    }


def chapter_detail_payload(chapter: Chapter) -> dict[str, Any]:
    book: Book = chapter.edition.book
    return {
        "id": chapter.pk,
        "edition_id": chapter.edition_id,
        "book": {
            "id": book.pk,
            "slug": book.slug,
            "title": book.title,
            "origin": book.origin,
        },
        "position": chapter.position,
        "title": chapter.title,
        "summary": chapter.summary,
        "origin": book.origin,
        "locked": False,
        "accessible": True,
        "objectives": objectives_payload(chapter),
    }


def edition_payload(edition: Edition, *, enrolled: bool) -> dict[str, Any]:
    book: Book = edition.book
    return {
        "id": edition.pk,
        "book": {
            "id": book.pk,
            "slug": book.slug,
            "title": book.title,
            "origin": book.origin,
        },
        "version": edition.version,
        "language": edition.language,
        "title": edition.title or book.title,
        "origin": book.origin,
        "enrolled": enrolled,
    }


def enrollment_payload(enrollment: Enrollment) -> dict[str, Any]:
    return {
        "id": enrollment.pk,
        "active": enrollment.is_active,
        "created_at": enrollment.created_at,
        "edition": edition_payload(enrollment.edition, enrolled=True),
    }


@transaction.atomic
def unlock_next_chapter(enrollment: Enrollment, chapter: Chapter) -> ChapterUnlock | None:
    """Registra uma única vez o desbloqueio do próximo capítulo da edição."""

    locked_enrollment = Enrollment.objects.select_for_update().get(pk=enrollment.pk)
    if locked_enrollment.edition_id != chapter.edition_id:
        raise ValueError("Capítulo não pertence à edição da matrícula.")
    if not locked_enrollment.is_active:
        raise ValueError("Matrícula inativa não desbloqueia capítulos.")
    if (
        primary_membership(locked_enrollment.user).organization_id
        != locked_enrollment.organization_id
    ):
        raise ValueError("Matrícula fora da organização atual.")
    if not chapter_is_unlocked(locked_enrollment, chapter):
        raise ValueError("Um capítulo bloqueado não libera o seguinte.")
    next_chapter = (
        Chapter.objects.filter(
            edition_id=locked_enrollment.edition_id,
            position=chapter.position + 1,
            is_published=True,
        )
        .order_by("position", "id")
        .first()
    )
    if next_chapter is None:
        return None
    unlock, _ = ChapterUnlock.objects.get_or_create(
        organization_id=locked_enrollment.organization_id,
        enrollment=locked_enrollment,
        chapter=next_chapter,
    )
    return unlock


def has_active_membership(user: User, organization_id: UUID) -> bool:
    return Membership.objects.filter(
        user=user, organization_id=organization_id, is_active=True
    ).exists()
