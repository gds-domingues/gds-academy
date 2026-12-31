"""Testes de catálogo, matrícula, isolamento, bloqueios e carga demo."""

from __future__ import annotations

import io
import json
import re
import uuid
from dataclasses import dataclass
from typing import Any

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, transaction
from django.test import Client, override_settings

from modules.accounts.models import Membership, User
from modules.accounts.services import ensure_user_scope
from modules.catalog.models import (
    Book,
    Chapter,
    ChapterObjective,
    ChapterUnlock,
    Course,
    CourseEdition,
    Edition,
    Enrollment,
    Objective,
    Origin,
)
from modules.catalog.services import unlock_next_chapter

from .conftest import PASSWORD, login, make_user, post_json

ERROR_KEYS = {"code", "message", "fields", "request_id"}


@dataclass
class BookFixture:
    course: Course
    book: Book
    edition: Edition
    chapters: list[Chapter]
    objectives: list[Objective]


def build_book(
    prefix: str,
    *,
    origin: str = Origin.PRODUCTION,
    chapter_count: int = 3,
    is_published: bool = True,
    objective_origin: str | None = None,
) -> BookFixture:
    course = Course.objects.create(
        slug=f"curso-{prefix}",
        title=f"Curso {prefix}",
        description=f"Curso fictício {prefix}.",
        origin=origin,
        is_published=is_published,
    )
    book = Book.objects.create(
        slug=f"livro-{prefix}",
        title=f"Livro {prefix}",
        subtitle=f"Subtítulo {prefix}",
        description=f"Livro fictício {prefix}.",
        origin=origin,
        is_published=is_published,
    )
    edition = Edition.objects.create(
        book=book,
        version=1,
        language="pt-BR",
        title=f"Edição {prefix}",
        is_published=is_published,
    )
    CourseEdition.objects.create(course=course, edition=edition, position=1)
    chapters: list[Chapter] = []
    objectives: list[Objective] = []
    for position in range(1, chapter_count + 1):
        chapter = Chapter.objects.create(
            edition=edition,
            position=position,
            title=f"Capítulo {position} de {prefix}",
            summary=f"Resumo {position} de {prefix}.",
            is_published=True,
        )
        chapters.append(chapter)
        objective = Objective.objects.create(
            code=f"{prefix.upper()}-C{position}-O1",
            title=f"Objetivo {position} de {prefix}",
            description=f"Descrição do objetivo {position}.",
            origin=objective_origin or origin,
        )
        ChapterObjective.objects.create(chapter=chapter, objective=objective, position=1)
        objectives.append(objective)
    return BookFixture(
        course=course,
        book=book,
        edition=edition,
        chapters=chapters,
        objectives=objectives,
    )


def enroll(client: Client, edition: Edition) -> Any:
    return post_json(client, "/api/v1/enrollments", {"edition": str(edition.pk)})


@pytest.fixture
def book_a(db: Any) -> BookFixture:
    return build_book("seguranca")


@pytest.fixture
def book_b(db: Any) -> BookFixture:
    return build_book("redes")


@pytest.mark.django_db
def test_courses_requires_authentication(client: Client) -> None:
    response = client.get("/api/v1/courses")

    assert response.status_code == 401
    body = response.json()
    assert set(body) == ERROR_KEYS
    assert body["code"] == "authentication_required"


@pytest.mark.django_db
def test_courses_lists_visible_editions_and_enrollment_flag(
    client_a: Client, book_a: BookFixture, book_b: BookFixture
) -> None:
    hidden = build_book("rascunho", is_published=False)
    demo = build_book("demo", origin=Origin.DEMO)

    first = client_a.get("/api/v1/courses")
    assert first.status_code == 200
    assert first["Cache-Control"] == "no-store"
    assert first["Pragma"] == "no-cache"
    body = first.json()
    assert set(body) == {"count", "next", "previous", "results"}
    assert body["count"] == 2
    assert body["next"] is None
    assert body["previous"] is None
    by_slug = {item["slug"]: item for item in body["results"]}
    assert set(by_slug) == {book_a.course.slug, book_b.course.slug}
    assert hidden.course.slug not in by_slug
    assert demo.course.slug not in by_slug
    course_item = by_slug[book_a.course.slug]
    assert set(course_item) == {"id", "slug", "title", "description", "origin", "editions"}
    assert course_item["origin"] == "production"
    assert len(course_item["editions"]) == 1
    edition_item = course_item["editions"][0]
    assert set(edition_item) == {
        "id",
        "book",
        "version",
        "language",
        "title",
        "origin",
        "enrolled",
    }
    assert edition_item["id"] == str(book_a.edition.pk)
    assert edition_item["enrolled"] is False
    assert set(edition_item["book"]) == {"id", "slug", "title", "origin"}

    created = enroll(client_a, book_a.edition)
    assert created.status_code == 201

    after = client_a.get("/api/v1/courses").json()
    flags = {item["slug"]: item["editions"][0]["enrolled"] for item in after["results"]}
    assert flags == {book_a.course.slug: True, book_b.course.slug: False}


@pytest.mark.django_db
def test_courses_paginates_collections(client_a: Client, book_a: BookFixture) -> None:
    build_book("extra-1")
    build_book("extra-2")

    first = client_a.get("/api/v1/courses", {"page_size": 2})
    assert first.status_code == 200
    body = first.json()
    assert body["count"] == 3
    assert len(body["results"]) == 2
    assert body["next"] is not None
    assert body["previous"] is None

    second = client_a.get("/api/v1/courses", {"page_size": 2, "page": 2})
    assert second.status_code == 200
    body = second.json()
    assert body["count"] == 3
    assert len(body["results"]) == 1
    assert body["next"] is None
    assert body["previous"] is not None

    out_of_range = client_a.get("/api/v1/courses", {"page": 99})
    assert out_of_range.status_code == 404
    assert out_of_range.json()["code"] == "not_found"


@pytest.mark.django_db
def test_demo_content_is_visible_only_with_demo_mode(
    client_a: Client, book_a: BookFixture, settings: Any
) -> None:
    settings.DEMO_MODE = True
    demo = build_book("demo-visivel", origin=Origin.DEMO)

    with_demo = client_a.get("/api/v1/courses").json()
    assert {item["slug"] for item in with_demo["results"]} == {
        book_a.course.slug,
        demo.course.slug,
    }

    settings.DEMO_MODE = False
    without_demo = client_a.get("/api/v1/courses").json()
    assert {item["slug"] for item in without_demo["results"]} == {book_a.course.slug}
    refused = enroll(client_a, demo.edition)
    assert refused.status_code == 404
    assert refused.json()["code"] == "not_found"
    detail = client_a.get(f"/api/v1/chapters/{demo.chapters[0].pk}")
    assert detail.status_code == 404
    assert detail.json()["code"] == "not_found"


@pytest.mark.django_db
def test_enrollment_is_idempotent_and_isolated_per_account(
    client_a: Client,
    client_b: Client,
    user_a: User,
    user_b: User,
    book_a: BookFixture,
    book_b: BookFixture,
) -> None:
    first = enroll(client_a, book_a.edition)
    assert first.status_code == 201
    first_body = first.json()
    assert set(first_body) == {"id", "active", "created_at", "edition"}
    assert first_body["active"] is True
    assert first_body["edition"]["id"] == str(book_a.edition.pk)
    assert first_body["edition"]["enrolled"] is True
    assert first["Cache-Control"] == "no-store"

    repeated = enroll(client_a, book_a.edition)
    assert repeated.status_code == 200
    assert repeated.json()["id"] == first_body["id"]
    assert Enrollment.objects.filter(user=user_a, edition=book_a.edition).count() == 1

    other = enroll(client_b, book_a.edition)
    assert other.status_code == 201
    assert other.json()["id"] != first_body["id"]

    second_book_for_a = enroll(client_a, book_b.edition)
    assert second_book_for_a.status_code == 201

    assert Enrollment.objects.filter(user=user_a).count() == 2
    assert Enrollment.objects.filter(user=user_b).count() == 1

    b_courses = client_b.get("/api/v1/courses").json()
    b_flags = {item["slug"]: item["editions"][0]["enrolled"] for item in b_courses["results"]}
    assert b_flags == {book_a.course.slug: True, book_b.course.slug: False}

    forbidden_list = client_b.get(f"/api/v1/editions/{book_b.edition.pk}/chapters")
    assert forbidden_list.status_code == 403
    assert forbidden_list.json()["code"] == "enrollment_required"


@pytest.mark.django_db
def test_enrollment_rejects_invalid_unknown_unpublished_and_demo_editions(
    client_a: Client, book_a: BookFixture, book_b: BookFixture
) -> None:
    unknown = enroll(client_a, Edition(pk=uuid.uuid4()))
    assert unknown.status_code == 404
    assert unknown.json()["code"] == "not_found"

    unpublished = build_book("nao-publicado", is_published=False)
    hidden = enroll(client_a, unpublished.edition)
    assert hidden.status_code == 404
    assert hidden.json()["code"] == "not_found"

    demo = build_book("demo-bloqueado", origin=Origin.DEMO)
    demo_refused = enroll(client_a, demo.edition)
    assert demo_refused.status_code == 404
    assert demo_refused.json()["code"] == "not_found"

    invalid = post_json(client_a, "/api/v1/enrollments", {"edition": "nao-e-uuid"})
    assert invalid.status_code == 400
    invalid_body = invalid.json()
    assert set(invalid_body) == ERROR_KEYS
    assert invalid_body["code"] == "validation_error"
    assert "edition" in invalid_body["fields"]

    missing = post_json(client_a, "/api/v1/enrollments", {})
    assert missing.status_code == 400
    assert missing.json()["code"] == "validation_error"
    assert "edition" in missing.json()["fields"]

    assert Enrollment.objects.count() == 0


@pytest.mark.django_db
def test_enrollment_requires_csrf_token(book_a: BookFixture) -> None:
    user = make_user("aluno_csrf")
    client = Client(enforce_csrf_checks=True)
    assert login(client, user.username).status_code == 200

    missing = client.post(
        "/api/v1/enrollments",
        data=json.dumps({"edition": str(book_a.edition.pk)}),
        content_type="application/json",
    )
    assert missing.status_code == 403
    body = missing.json()
    assert set(body) == ERROR_KEYS
    assert body["code"] == "csrf_failed"
    assert body["request_id"] == missing["X-Request-ID"]
    assert Enrollment.objects.count() == 0

    ok = post_json(client, "/api/v1/enrollments", {"edition": str(book_a.edition.pk)})
    assert ok.status_code == 201


@pytest.mark.django_db
def test_chapter_list_hides_locked_content_and_requires_enrollment(
    client_a: Client, client_b: Client, book_a: BookFixture
) -> None:
    no_enrollment = client_a.get(f"/api/v1/editions/{book_a.edition.pk}/chapters")
    assert no_enrollment.status_code == 403
    assert no_enrollment.json()["code"] == "enrollment_required"

    assert enroll(client_a, book_a.edition).status_code == 201
    first = client_a.get(f"/api/v1/editions/{book_a.edition.pk}/chapters")
    assert first.status_code == 200
    assert first["Cache-Control"] == "no-store"
    body = first.json()
    assert set(body) == {"count", "next", "previous", "results"}
    assert body["count"] == 3
    assert [item["position"] for item in body["results"]] == [1, 2, 3]
    assert [item["locked"] for item in body["results"]] == [False, True, True]
    assert [item["accessible"] for item in body["results"]] == [True, False, False]
    assert [item["id"] for item in body["results"]] == [
        str(chapter.pk) for chapter in book_a.chapters
    ]
    first_chapter = body["results"][0]
    assert set(first_chapter) == {
        "id",
        "position",
        "title",
        "summary",
        "locked",
        "accessible",
        "objectives",
    }
    assert [objective["code"] for objective in first_chapter["objectives"]] == ["SEGURANCA-C1-O1"]

    b_view = client_b.get(f"/api/v1/editions/{book_a.edition.pk}/chapters")
    assert b_view.status_code == 403
    assert b_view.json()["code"] == "enrollment_required"

    unknown = client_a.get(f"/api/v1/editions/{uuid.uuid4()}/chapters")
    assert unknown.status_code == 404
    assert unknown.json()["code"] == "not_found"

    malformed = client_a.get("/api/v1/editions/nao-e-uuid/chapters")
    assert malformed.status_code == 404
    assert malformed.json()["code"] == "not_found"


@pytest.mark.django_db
def test_direct_access_to_chapter_enforces_enrollment_and_unlock(
    client_a: Client, client_b: Client, book_a: BookFixture
) -> None:
    chapter_one, chapter_two, chapter_three = book_a.chapters

    no_enrollment = client_a.get(f"/api/v1/chapters/{chapter_one.pk}")
    assert no_enrollment.status_code == 403
    body = no_enrollment.json()
    assert set(body) == ERROR_KEYS
    assert body["code"] == "enrollment_required"

    assert enroll(client_a, book_a.edition).status_code == 201

    allowed = client_a.get(f"/api/v1/chapters/{chapter_one.pk}")
    assert allowed.status_code == 200
    assert allowed["Cache-Control"] == "no-store"
    detail = allowed.json()
    assert set(detail) == {
        "id",
        "edition_id",
        "book",
        "position",
        "title",
        "summary",
        "origin",
        "locked",
        "accessible",
        "objectives",
    }
    assert detail["id"] == str(chapter_one.pk)
    assert detail["edition_id"] == str(book_a.edition.pk)
    assert detail["book"]["slug"] == book_a.book.slug
    assert detail["origin"] == "production"
    assert detail["locked"] is False
    assert detail["accessible"] is True
    assert [objective["code"] for objective in detail["objectives"]] == ["SEGURANCA-C1-O1"]

    for locked in (chapter_two, chapter_three):
        blocked = client_a.get(f"/api/v1/chapters/{locked.pk}")
        assert blocked.status_code == 403
        blocked_body = blocked.json()
        assert set(blocked_body) == ERROR_KEYS
        assert blocked_body["code"] == "chapter_locked"
        assert blocked_body["fields"] == {
            "chapter": ["Conclua o capítulo anterior para desbloquear."]
        }
        assert blocked_body["request_id"] == blocked["X-Request-ID"]

    other_without_enrollment = client_b.get(f"/api/v1/chapters/{chapter_one.pk}")
    assert other_without_enrollment.status_code == 403
    assert other_without_enrollment.json()["code"] == "enrollment_required"

    assert enroll(client_b, book_a.edition).status_code == 201
    other_locked = client_b.get(f"/api/v1/chapters/{chapter_two.pk}")
    assert other_locked.status_code == 403
    assert other_locked.json()["code"] == "chapter_locked"

    unknown = client_a.get(f"/api/v1/chapters/{uuid.uuid4()}")
    assert unknown.status_code == 404
    assert unknown.json()["code"] == "not_found"


@pytest.mark.django_db
def test_unlock_opens_only_next_chapter_in_same_enrollment_and_is_idempotent(
    client_a: Client, client_b: Client, user_a: User, user_b: User, book_a: BookFixture
) -> None:
    assert enroll(client_a, book_a.edition).status_code == 201
    assert enroll(client_b, book_a.edition).status_code == 201
    enrollment = Enrollment.objects.get(user=user_a, edition=book_a.edition)
    chapter_one, chapter_two, chapter_three = book_a.chapters

    first_unlock = unlock_next_chapter(enrollment, chapter_one)
    assert first_unlock is not None
    assert first_unlock.chapter_id == chapter_two.pk
    assert ChapterUnlock.objects.filter(enrollment=enrollment).count() == 1

    assert client_a.get(f"/api/v1/chapters/{chapter_two.pk}").status_code == 200
    still_locked = client_a.get(f"/api/v1/chapters/{chapter_three.pk}")
    assert still_locked.status_code == 403
    assert still_locked.json()["code"] == "chapter_locked"

    again = unlock_next_chapter(enrollment, chapter_one)
    assert again is not None
    assert again.pk == first_unlock.pk
    assert ChapterUnlock.objects.filter(enrollment=enrollment).count() == 1
    assert client_a.get(f"/api/v1/chapters/{chapter_three.pk}").status_code == 403

    listing = client_a.get(f"/api/v1/editions/{book_a.edition.pk}/chapters").json()
    assert [item["locked"] for item in listing["results"]] == [False, False, True]
    assert [item["accessible"] for item in listing["results"]] == [True, True, False]

    second_unlock = unlock_next_chapter(enrollment, chapter_two)
    assert second_unlock is not None
    assert second_unlock.chapter_id == chapter_three.pk
    assert client_a.get(f"/api/v1/chapters/{chapter_three.pk}").status_code == 200
    assert unlock_next_chapter(enrollment, chapter_three) is None

    other_view = client_b.get(f"/api/v1/chapters/{chapter_two.pk}")
    assert other_view.status_code == 403
    assert other_view.json()["code"] == "chapter_locked"
    assert not ChapterUnlock.objects.filter(enrollment__user=user_b).exists()


@pytest.mark.django_db
def test_two_accounts_and_two_books_do_not_share_progress(
    client_a: Client, client_b: Client, user_a: User, book_a: BookFixture, book_b: BookFixture
) -> None:
    for client in (client_a, client_b):
        assert enroll(client, book_a.edition).status_code == 201
        assert enroll(client, book_b.edition).status_code == 201

    enrollment_a_book_a = Enrollment.objects.get(user=user_a, edition=book_a.edition)
    unlock_next_chapter(enrollment_a_book_a, book_a.chapters[0])

    assert client_a.get(f"/api/v1/chapters/{book_a.chapters[1].pk}").status_code == 200
    crossed_book = client_a.get(f"/api/v1/chapters/{book_b.chapters[1].pk}")
    assert crossed_book.status_code == 403
    assert crossed_book.json()["code"] == "chapter_locked"

    other_account_same_book = client_b.get(f"/api/v1/chapters/{book_a.chapters[1].pk}")
    assert other_account_same_book.status_code == 403
    assert other_account_same_book.json()["code"] == "chapter_locked"

    other_account_other_book = client_b.get(f"/api/v1/chapters/{book_b.chapters[1].pk}")
    assert other_account_other_book.status_code == 403
    assert other_account_other_book.json()["code"] == "chapter_locked"

    listing_b = client_b.get(f"/api/v1/editions/{book_a.edition.pk}/chapters").json()
    assert [item["locked"] for item in listing_b["results"]] == [False, True, True]

    assert ChapterUnlock.objects.count() == 1


@pytest.mark.django_db
def test_unlock_rejects_foreign_chapter_and_inactive_enrollment(
    user_a: User, book_a: BookFixture, book_b: BookFixture
) -> None:
    enrollment = Enrollment.objects.create(
        organization_id=Membership.objects.get(user=user_a).organization_id,
        user=user_a,
        edition=book_a.edition,
        is_active=True,
    )

    with pytest.raises(ValueError):
        unlock_next_chapter(enrollment, book_b.chapters[0])

    enrollment.is_active = False
    enrollment.save(update_fields=["is_active"])
    with pytest.raises(ValueError):
        unlock_next_chapter(enrollment, book_a.chapters[0])
    assert ChapterUnlock.objects.count() == 0

    single = build_book("capitulo-unico", chapter_count=1)
    single_enrollment = Enrollment.objects.create(
        organization_id=Membership.objects.get(user=user_a).organization_id,
        user=user_a,
        edition=single.edition,
        is_active=True,
    )
    assert unlock_next_chapter(single_enrollment, single.chapters[0]) is None


@pytest.mark.django_db
def test_objectives_from_other_origin_are_not_exposed(
    client_a: Client, book_a: BookFixture
) -> None:
    demo_objective = Objective.objects.create(
        code="DEMO-OCULTO-1", title="Objetivo demo", origin=Origin.DEMO
    )
    ChapterObjective.objects.create(
        chapter=book_a.chapters[0], objective=demo_objective, position=2
    )
    assert enroll(client_a, book_a.edition).status_code == 201

    listing = client_a.get(f"/api/v1/editions/{book_a.edition.pk}/chapters").json()
    assert [o["code"] for o in listing["results"][0]["objectives"]] == ["SEGURANCA-C1-O1"]

    detail = client_a.get(f"/api/v1/chapters/{book_a.chapters[0].pk}").json()
    assert [o["code"] for o in detail["objectives"]] == ["SEGURANCA-C1-O1"]


@pytest.mark.django_db
def test_catalog_and_enrollment_constraints(
    client_a: Client, user_a: User, book_a: BookFixture
) -> None:
    assert enroll(client_a, book_a.edition).status_code == 201
    organization = Membership.objects.get(user=user_a).organization

    with pytest.raises(IntegrityError), transaction.atomic():
        Enrollment.objects.create(
            organization=organization,
            user=user_a,
            edition=book_a.edition,
            is_active=True,
        )

    # Matrículas inativas podem coexistir; só a ativa é única por conta e edição.
    Enrollment.objects.create(
        organization=organization,
        user=user_a,
        edition=book_a.edition,
        is_active=False,
    )
    Enrollment.objects.create(
        organization=organization,
        user=user_a,
        edition=book_a.edition,
        is_active=False,
    )

    with pytest.raises(IntegrityError), transaction.atomic():
        Chapter.objects.create(edition=book_a.edition, position=1, title="Capítulo duplicado")

    with pytest.raises(IntegrityError), transaction.atomic():
        CourseEdition.objects.create(
            course=book_a.course,
            edition=book_a.edition,
            position=2,
        )

    second_edition = Edition.objects.create(book=book_a.book, version=2, language="pt-BR")
    with pytest.raises(IntegrityError), transaction.atomic():
        CourseEdition.objects.create(
            course=book_a.course,
            edition=second_edition,
            position=1,
        )


@pytest.mark.django_db
def test_seed_demo_requires_demo_mode() -> None:
    with pytest.raises(CommandError):
        call_command("seed_demo")

    assert Course.objects.count() == 0
    assert Book.objects.count() == 0
    assert Edition.objects.count() == 0
    assert Chapter.objects.count() == 0
    assert Objective.objects.count() == 0
    assert User.objects.count() == 0


@pytest.mark.django_db
def test_seed_demo_is_idempotent_and_hidden_when_mode_turns_off(
    client_a: Client, settings: Any
) -> None:
    settings.DEMO_MODE = True
    out = io.StringIO()
    call_command("seed_demo", stdout=out)
    first_output = out.getvalue()
    assert "2 livros" in first_output
    assert "4 capítulos" in first_output
    assert "8 objetivos" in first_output

    counts = {
        "courses": Course.objects.count(),
        "books": Book.objects.count(),
        "editions": Edition.objects.count(),
        "chapters": Chapter.objects.count(),
        "objectives": Objective.objects.count(),
        "links": CourseEdition.objects.count(),
    }
    assert counts == {
        "courses": 2,
        "books": 2,
        "editions": 2,
        "chapters": 4,
        "objectives": 8,
        "links": 2,
    }
    assert set(Course.objects.values_list("origin", flat=True)) == {Origin.DEMO}
    assert set(Book.objects.values_list("origin", flat=True)) == {Origin.DEMO}
    assert set(Objective.objects.values_list("origin", flat=True)) == {Origin.DEMO}

    call_command("seed_demo", stdout=io.StringIO())
    assert Course.objects.count() == counts["courses"]
    assert Book.objects.count() == counts["books"]
    assert Edition.objects.count() == counts["editions"]
    assert Chapter.objects.count() == counts["chapters"]
    assert Objective.objects.count() == counts["objectives"]
    assert CourseEdition.objects.count() == counts["links"]

    visible = client_a.get("/api/v1/courses").json()
    assert visible["count"] == 2
    titles = [item["title"] for item in visible["results"]]
    assert any("Segurança+" in title for title in titles)
    assert any("Redes" in title for title in titles)
    demo_edition = Edition.objects.get(book__slug="seguranca-mais-guia-demo")
    first_chapter = Chapter.objects.get(edition=demo_edition, position=1)
    second_chapter = Chapter.objects.get(edition=demo_edition, position=2)
    assert len(first_chapter.chapter_objectives.all()) == 3
    assert len(second_chapter.chapter_objectives.all()) == 3

    assert enroll(client_a, demo_edition).status_code == 201
    assert client_a.get(f"/api/v1/chapters/{first_chapter.pk}").status_code == 200
    blocked = client_a.get(f"/api/v1/chapters/{second_chapter.pk}")
    assert blocked.status_code == 403
    assert blocked.json()["code"] == "chapter_locked"

    settings.DEMO_MODE = False
    hidden = client_a.get("/api/v1/courses").json()
    assert hidden["count"] == 0
    assert hidden["results"] == []
    hidden_detail = client_a.get(f"/api/v1/chapters/{first_chapter.pk}")
    assert hidden_detail.status_code == 404
    assert hidden_detail.json()["code"] == "not_found"
    hidden_list = client_a.get(f"/api/v1/editions/{demo_edition.pk}/chapters")
    assert hidden_list.status_code == 404


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_seed_demo_student_uses_random_password_shown_once() -> None:
    out = io.StringIO()
    call_command("seed_demo", "--student", stdout=out)
    first_output = out.getvalue()
    match = re.search(r"username=(\S+) senha=(\S+)", first_output)
    assert match is not None
    username, temporary_password = match.groups()
    assert username == "demo_aluno"
    assert len(temporary_password) >= 12
    assert "senha universal" not in first_output.lower()

    user = User.objects.get(username=username)
    assert user.check_password(temporary_password)
    membership = Membership.objects.get(user=user)
    assert membership.organization.is_demo is True
    assert ensure_user_scope(user) == user.profile

    client = Client()
    logged_in = login(client, username, temporary_password)
    assert logged_in.status_code == 200
    assert logged_in.json()["organization"]["is_demo"] is True

    again = io.StringIO()
    call_command("seed_demo", "--student", stdout=again)
    second_output = again.getvalue()
    assert "já existe" in second_output
    assert temporary_password not in second_output
    assert User.objects.filter(username=username).count() == 1
    user.refresh_from_db()
    assert user.check_password(temporary_password)
    assert User.objects.filter(username="demo_aluno").count() == 1
    assert temporary_password != PASSWORD
