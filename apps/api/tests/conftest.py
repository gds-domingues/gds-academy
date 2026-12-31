"""Utilitários de teste: dados fictícios, CSRF e limpeza de throttle."""

from __future__ import annotations

import json
from typing import Any

import pytest
from django.core.cache import cache
from django.http import HttpResponse
from django.test import Client

PASSWORD = "Senha-Ficticia-123!"


@pytest.fixture(autouse=True)
def clear_throttle_cache() -> Any:
    cache.clear()
    yield
    cache.clear()


def csrf_token(client: Client) -> str:
    response = client.get("/api/v1/auth/csrf")
    assert response.status_code == 200
    return str(response.json()["csrf_token"])


def post_json(
    client: Client,
    path: str,
    payload: dict[str, Any] | None = None,
    *,
    with_csrf: bool = True,
    **extra: Any,
) -> HttpResponse:
    headers: dict[str, Any] = dict(extra)
    if with_csrf:
        headers["HTTP_X_CSRFTOKEN"] = csrf_token(client)
    return client.post(
        path,
        data=json.dumps(payload if payload is not None else {}),
        content_type="application/json",
        **headers,
    )


def put_json(
    client: Client,
    path: str,
    payload: dict[str, Any] | None = None,
    *,
    with_csrf: bool = True,
    **extra: Any,
) -> HttpResponse:
    headers: dict[str, Any] = dict(extra)
    if with_csrf:
        headers["HTTP_X_CSRFTOKEN"] = csrf_token(client)
    return client.put(
        path,
        data=json.dumps(payload if payload is not None else {}),
        content_type="application/json",
        **headers,
    )


def login(client: Client, username: str, password: str = PASSWORD) -> HttpResponse:
    return post_json(
        client,
        "/api/v1/auth/login",
        {"username": username, "password": password},
    )


def make_user(username: str, password: str = PASSWORD, **extra: Any) -> Any:
    from modules.accounts.models import User

    extra.setdefault("display_name", username.replace("_", " ").title())
    return User.objects.create_user(username=username, password=password, **extra)


@pytest.fixture
def user_a(db: Any) -> Any:
    return make_user("aluno_a")


@pytest.fixture
def user_b(db: Any) -> Any:
    return make_user("aluno_b")


@pytest.fixture
def client_a(user_a: Any) -> Client:
    client = Client()
    response = login(client, user_a.username)
    assert response.status_code == 200
    return client


@pytest.fixture
def client_b(user_b: Any) -> Client:
    client = Client()
    response = login(client, user_b.username)
    assert response.status_code == 200
    return client
