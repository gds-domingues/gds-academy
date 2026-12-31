"""Regressões independentes da integração de contas e catálogo."""

from concurrent.futures import ThreadPoolExecutor
from io import StringIO
from threading import Barrier

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import connection, connections
from django.test import Client, override_settings

from modules.accounts.models import Membership, Organization, Role
from modules.accounts.services import user_has_role
from modules.catalog.models import Book, ChapterUnlock, Enrollment, Origin
from modules.catalog.services import enroll, unlock_next_chapter

from .conftest import login, make_user
from .test_catalog import build_book


@pytest.mark.django_db
def test_revoked_scope_is_not_recreated(client_a, user_a):
    book = build_book("revogado")
    enroll(user_a, book.edition.pk)
    user_a.memberships.update(is_active=False)
    assert client_a.get("/api/v1/me").status_code == 403
    assert client_a.get("/api/v1/courses").status_code == 403
    assert client_a.get(f"/api/v1/chapters/{book.chapters[0].pk}").status_code == 403
    assert not user_a.memberships.filter(is_active=True).exists()
    other = Client()
    assert login(other, user_a.username).status_code == 403
    assert "_auth_user_id" not in other.session


@pytest.mark.django_db
def test_scope_change_isolates_progress_and_privileges(client_a, user_a):
    book = build_book("ambientes")
    first = user_a.memberships.get()
    enrollment, _ = enroll(user_a, book.edition.pk)
    unlock_next_chapter(enrollment, book.chapters[0])
    second = Membership.objects.create(
        organization=Organization.objects.create(name="Segunda", slug="segunda"),
        user=user_a,
        role=Role.REVIEWER,
    )
    assert not user_has_role(user_a, Role.REVIEWER)
    first.is_active = False
    first.save()
    assert client_a.get("/api/v1/me").json()["roles"] == ["reviewer"]
    new_enrollment, created = enroll(user_a, book.edition.pk)
    assert created and new_enrollment.organization_id == second.organization_id
    assert client_a.get(f"/api/v1/chapters/{book.chapters[1].pk}").status_code == 403
    first.is_active = True
    first.save()
    assert client_a.get(f"/api/v1/chapters/{book.chapters[1].pk}").status_code == 200


@pytest.mark.django_db
def test_locked_chapter_cannot_unlock_another(user_a):
    book = build_book("sequencia")
    enrollment, _ = enroll(user_a, book.edition.pk)
    with pytest.raises(ValueError, match="bloqueado"):
        unlock_next_chapter(enrollment, book.chapters[1])
    assert not enrollment.unlocks.exists()


@pytest.mark.django_db
def test_demo_account_disabled_outside_demo():
    with override_settings(DEMO_MODE=True):
        user = make_user("aluno_demo")
        client = Client()
        assert login(client, user.username).status_code == 200
    assert client.get("/api/v1/me").status_code == 403
    assert login(Client(), user.username).status_code == 403


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_seed_never_relabels_non_demo_book():
    book = Book.objects.create(slug="seguranca-mais-guia-demo", title="Preservar")
    with pytest.raises(CommandError):
        call_command("seed_demo", stdout=StringIO())
    book.refresh_from_db()
    assert book.origin == Origin.PRODUCTION and book.title == "Preservar"


@pytest.mark.django_db(transaction=True)
def test_concurrent_enroll_and_unlock():
    if connection.vendor != "postgresql":
        pytest.skip("Requer bloqueio de linhas do PostgreSQL")
    user = make_user("concorrencia")
    book = build_book("simultaneo")
    barrier = Barrier(2, timeout=10)

    def run():
        try:
            barrier.wait()
            enrollment, created = enroll(user, book.edition.pk)
            barrier.wait()
            unlock = unlock_next_chapter(enrollment, book.chapters[0])
            return enrollment.pk, created, unlock.pk
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        a, b = [f.result(timeout=20) for f in [pool.submit(run), pool.submit(run)]]
    assert a[0] == b[0] and a[1] != b[1] and a[2] == b[2]
    assert Enrollment.objects.count() == ChapterUnlock.objects.count() == 1
