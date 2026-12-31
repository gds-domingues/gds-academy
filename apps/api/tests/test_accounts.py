"""Testes de usuário UUID, sessão, CSRF, escopo pessoal e papéis."""

from __future__ import annotations

import pytest
from django.conf import settings
from django.contrib.sessions.models import Session
from django.db import IntegrityError, transaction
from django.middleware.csrf import _unmask_cipher_token
from django.test import Client, override_settings

from modules.accounts.models import Membership, Organization, Profile, Role, User
from modules.accounts.services import ensure_user_scope, user_has_role, user_roles

from .conftest import PASSWORD, csrf_token, login, make_user, post_json

ERROR_KEYS = {"code", "message", "fields", "request_id"}


@pytest.mark.django_db
def test_csrf_endpoint_sets_cookie_and_private_cache_headers(client: Client) -> None:
    response = client.get("/api/v1/auth/csrf")

    assert response.status_code == 200
    token = response.json()["csrf_token"]
    assert token
    cookie = response.cookies[settings.CSRF_COOKIE_NAME]
    assert cookie.value
    assert _unmask_cipher_token(token) == cookie.value
    assert cookie["path"] == "/"
    assert not bool(cookie["httponly"])
    assert cookie["samesite"] == "Lax"
    assert response["Cache-Control"] == "no-store"
    assert response["Pragma"] == "no-cache"
    assert "Cookie" in response["Vary"]
    assert response["X-Request-ID"]


@pytest.mark.django_db
def test_login_requires_csrf_and_works_with_valid_token() -> None:
    make_user("alice")
    enforced = Client(enforce_csrf_checks=True)

    missing = enforced.post(
        "/api/v1/auth/login",
        data='{"username": "alice", "password": "qualquer"}',
        content_type="application/json",
    )

    assert missing.status_code == 403
    body = missing.json()
    assert set(body) == ERROR_KEYS
    assert body["code"] == "csrf_failed"
    assert body["fields"] == {}
    assert body["request_id"] == missing["X-Request-ID"]

    token = csrf_token(enforced)
    ok = enforced.post(
        "/api/v1/auth/login",
        data=f'{{"username": "alice", "password": "{PASSWORD}"}}',
        content_type="application/json",
        HTTP_X_CSRFTOKEN=token,
    )

    assert ok.status_code == 200
    assert ok.json()["username"] == "alice"

    logout_without_token = enforced.post("/api/v1/auth/logout")
    assert logout_without_token.status_code == 403
    assert logout_without_token.json()["code"] == "csrf_failed"

    new_token = csrf_token(enforced)
    logout_ok = enforced.post("/api/v1/auth/logout", HTTP_X_CSRFTOKEN=new_token)
    assert logout_ok.status_code == 204


@pytest.mark.django_db
@pytest.mark.parametrize("case", ["wrong_password", "unknown_user", "inactive"])
def test_invalid_login_is_generic_401(case: str) -> None:
    user = make_user("alice")
    if case == "inactive":
        user.is_active = False
        user.save(update_fields=["is_active"])
    client = Client()

    if case == "wrong_password":
        response = login(client, "alice", "Senha-Errada-999!")
    elif case == "unknown_user":
        response = login(client, "ninguem", PASSWORD)
    else:
        response = login(client, "alice", PASSWORD)

    assert response.status_code == 401
    body = response.json()
    assert set(body) == ERROR_KEYS
    assert body["code"] == "invalid_credentials"
    assert body["message"] == "Usuário ou senha inválidos."
    assert body["fields"] == {}
    assert body["request_id"] == response["X-Request-ID"]


@pytest.mark.django_db
def test_login_validates_payload_fields() -> None:
    client = Client()

    response = post_json(client, "/api/v1/auth/login", {"username": "alice"})

    assert response.status_code == 400
    body = response.json()
    assert body["code"] == "validation_error"
    assert "password" in body["fields"]
    assert body["request_id"] == response["X-Request-ID"]


@pytest.mark.django_db
def test_login_rotates_session_and_sets_secure_cookie_attributes() -> None:
    user = make_user("alice")
    client = Client()
    session = client.session
    session["pre_login_marker"] = "ficticio"
    session.save()
    old_key = session.session_key
    assert old_key

    response = login(client, "alice")

    assert response.status_code == 200
    new_key = client.cookies[settings.SESSION_COOKIE_NAME].value
    assert new_key
    assert new_key != old_key
    assert not Session.objects.filter(session_key=old_key).exists()
    assert Session.objects.filter(session_key=new_key).exists()
    cookie = response.cookies[settings.SESSION_COOKIE_NAME]
    assert bool(cookie["httponly"])
    assert cookie["samesite"] == "Lax"
    assert str(user.pk) == str(
        Session.objects.get(session_key=new_key).get_decoded()["_auth_user_id"]
    )
    assert response["Cache-Control"] == "no-store"
    assert response["Pragma"] == "no-cache"


@pytest.mark.django_db
def test_me_returns_scope_roles_and_profile_from_session(client_a: Client, user_a: User) -> None:
    response = client_a.get("/api/v1/me")

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {
        "id",
        "username",
        "display_name",
        "email",
        "language",
        "timezone",
        "roles",
        "organization",
    }
    assert body["id"] == str(user_a.pk)
    assert body["username"] == "aluno_a"
    assert body["display_name"] == "Aluno A"
    assert body["language"] == "pt-BR"
    assert body["timezone"] == "UTC"
    assert body["roles"] == ["student"]
    assert body["organization"]["is_demo"] is False
    assert body["organization"]["slug"] == f"pessoal-{user_a.pk.hex[:16]}"
    assert response["Cache-Control"] == "no-store"
    assert response["Pragma"] == "no-cache"


@pytest.mark.django_db
def test_me_requires_authentication(client: Client) -> None:
    response = client.get("/api/v1/me")

    assert response.status_code == 401
    body = response.json()
    assert set(body) == ERROR_KEYS
    assert body["code"] == "authentication_required"
    assert body["request_id"] == response["X-Request-ID"]


@pytest.mark.django_db
def test_logout_flushes_session_and_blocks_me(client_a: Client, user_a: User) -> None:
    old_key = client_a.cookies[settings.SESSION_COOKIE_NAME].value
    assert Session.objects.filter(session_key=old_key).exists()

    response = post_json(client_a, "/api/v1/auth/logout")

    assert response.status_code == 204
    assert not Session.objects.filter(session_key=old_key).exists()
    after = client_a.get("/api/v1/me")
    assert after.status_code == 401
    assert after.json()["code"] == "authentication_required"


@pytest.mark.django_db
def test_custom_user_has_uuid_password_hash_and_personal_scope() -> None:
    user = make_user("alice")

    assert isinstance(user.pk, type(user.pk)) and user.pk.version == 4
    assert user.password != PASSWORD
    assert user.password.startswith(("pbkdf2_", "scrypt:"))
    assert user.check_password(PASSWORD)
    profile = Profile.objects.get(user=user)
    assert profile.language == "pt-BR"
    assert profile.timezone_name == "UTC"
    memberships = Membership.objects.filter(user=user)
    assert memberships.count() == 1
    membership = memberships.get()
    assert membership.role == Role.STUDENT
    assert membership.organization.is_demo is False
    assert membership.organization.slug == f"pessoal-{user.pk.hex[:16]}"
    assert ensure_user_scope(user) == profile
    assert Organization.objects.filter(memberships__user=user).count() == 1
    assert Membership.objects.filter(user=user).count() == 1


@pytest.mark.django_db
def test_superuser_receives_admin_role(client: Client) -> None:
    user = User.objects.create_superuser("admin_ficticio", PASSWORD, email="admin@example.test")

    assert user_has_role(user, Role.ADMIN)
    assert user_roles(user) == ["admin"]
    response = login(client, "admin_ficticio")
    assert response.status_code == 200
    assert response.json()["roles"] == ["admin"]


@pytest.mark.django_db
def test_membership_roles_are_unique_and_validated(client_a: Client, user_a: User) -> None:
    personal = Membership.objects.get(user=user_a)
    second_org = Organization.objects.create(name="Organização Fictícia", slug="org-ficticia")
    Membership.objects.create(organization=second_org, user=user_a, role=Role.AUTHOR)

    me = client_a.get("/api/v1/me").json()
    assert me["roles"] == ["student"]
    assert me["organization"]["id"] == str(personal.organization_id)
    assert not user_has_role(user_a, Role.AUTHOR)
    assert user_has_role(user_a, Role.STUDENT)
    assert not user_has_role(user_a, Role.REVIEWER)

    with pytest.raises(IntegrityError), transaction.atomic():
        Membership.objects.create(
            organization=personal.organization, user=user_a, role=Role.STUDENT
        )

    with pytest.raises(IntegrityError), transaction.atomic():
        Membership.objects.create(organization=second_org, user=make_user("outro"), role="invalido")


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_demo_mode_marks_new_personal_scope_as_demo() -> None:
    user = make_user("alice_demo")
    membership = Membership.objects.get(user=user)

    assert membership.organization.is_demo is True
    assert user_has_role(user, Role.STUDENT)


@pytest.mark.django_db
def test_login_is_throttled_with_retry_after(client: Client) -> None:
    make_user("alice")

    for _ in range(10):
        response = login(client, "alice", "Senha-Errada-999!")
        assert response.status_code == 401

    blocked = login(client, "alice", "Senha-Errada-999!")
    assert blocked.status_code == 429
    body = blocked.json()
    assert set(body) == ERROR_KEYS
    assert body["code"] == "rate_limited"
    assert body["request_id"] == blocked["X-Request-ID"]
    assert int(blocked["Retry-After"]) >= 1

    other_user = login(client, "outra_conta", "Senha-Errada-999!")
    assert other_user.status_code == 401
