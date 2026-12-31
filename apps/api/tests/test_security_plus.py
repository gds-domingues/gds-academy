"""Integração do curso aberto de teste e isolamento da conta pública."""

from collections import Counter

import pytest
from django.contrib.auth import authenticate
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import Client

from modules.accounts.models import User
from modules.assessment.attempts.services import candidate_pool
from modules.assessment.selection.planner import select
from modules.catalog.models import Book
from modules.content.models import LessonSection
from modules.questions.matrix import EXAM_MATRIX_QUOTA


@pytest.mark.django_db
def test_only_in_isolated_demo(settings):
    settings.DEMO_MODE = False
    with pytest.raises(CommandError):
        call_command("seed_security_plus")
    settings.DEMO_MODE = True
    Book.objects.create(title="Teste", slug="restrito")
    with pytest.raises(CommandError):
        call_command("seed_security_plus")
    assert not User.objects.exists()


@pytest.mark.django_db
def test_never_resets_existing_user(settings):
    settings.DEMO_MODE = True
    user = User.objects.create_user("aluno", password="anterior")
    with pytest.raises(CommandError):
        call_command("seed_security_plus")
    user.refresh_from_db()
    assert user.check_password("anterior") and not user.demo_student
    assert not Book.objects.exists()


@pytest.mark.django_db
def test_public_course_access_and_retries(settings):
    settings.DEMO_MODE = True
    call_command("seed_security_plus")
    client = Client()
    assert client.login(username="aluno", password="aluno")
    me = client.get("/api/v1/me").json()
    assert me["roles"] == ["student"] and me["organization"]["is_demo"]
    assert client.get("/api/v1/studio").status_code == 403
    user = User.objects.get(username="aluno")
    enrollment = user.enrollments.get()
    first_id = enrollment.id
    call_command("seed_security_plus")
    assert user.enrollments.get().id == first_id
    edition = enrollment.edition
    rows = client.get(f"/api/v1/editions/{edition.pk}/chapters").json()["results"]
    assert len(rows) == 5 and [c["locked"] for c in rows] == [False, True, True, True, True]
    assert edition.question_versions.count() == 200
    for chapter in edition.chapters.all():
        assert chapter.lessons.count() == 4
        pool = list(candidate_pool(chapter))
        assert len(pool) == 40
        sources = set(
            LessonSection.objects.filter(lesson__chapter=chapter).values_list("title", flat=True)
        )
        assert (
            set(chapter.question_families.values_list("versions__source_section", flat=True))
            == sources
        )
        first, _ = select(pool, set(), Counter(), Counter())
        seen = {x.family_id for x in first}
        second, _ = select(pool, seen, Counter(seen), Counter())
        assert seen.isdisjoint(v.family_id for v in second)
        for draw in (first, second):
            assert Counter(v.difficulty for v in draw) == EXAM_MATRIX_QUOTA
    settings.DEMO_MODE = False
    assert authenticate(username="aluno", password="aluno") is None
    assert client.get("/api/v1/me").status_code in (401, 403)
    settings.DEMO_MODE = True
    user.is_staff = True
    user.save()
    assert authenticate(username="aluno", password="aluno") is None
