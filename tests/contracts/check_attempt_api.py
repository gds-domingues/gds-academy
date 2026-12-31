"""Contrato HTTP de T06 em SQLite descartável com dois alunos e CSRF real."""

import os
import secrets
import sys
from io import StringIO
from pathlib import Path

from test_pilot import validate_open_demo

ROOT = Path(__file__).resolve().parents[2]


def exercise():
    from django.conf import settings
    from django.core.management import call_command
    from django.db import connection
    from django.test import Client, override_settings
    from modules.accounts.models import User
    from modules.catalog.models import Chapter

    if connection.vendor != "sqlite" or connection.settings_dict["NAME"] != ":memory:":
        raise RuntimeError("Use exclusivamente o banco temporário em memória.")
    call_command("migrate", verbosity=0)
    call_command("seed_demo", stdout=StringIO())
    first, second = Chapter.objects.filter(
        edition__book__slug="seguranca-mais-guia-demo"
    ).order_by("position")

    def request(client, method, path, expected, data=None, csrf=True):
        headers = {}
        if csrf and method != "get":
            headers["X-CSRFToken"] = client.get("/api/v1/auth/csrf").json()[
                "csrf_token"
            ]
        response = getattr(client, method)(
            "/api/v1" + path,
            data=data,
            content_type="application/json",
            headers=headers,
        )
        assert response.status_code in expected, (
            method,
            path,
            response.status_code,
            expected,
        )
        assert "no-store" in response.get("Cache-Control", ""), path
        body = response.json()
        if response.status_code >= 400:
            assert set(body) == {"code", "message", "fields", "request_id"}
        return body

    def student(name):
        password = secrets.token_urlsafe(24)
        User.objects.create_user(name, password)
        client = Client(enforce_csrf_checks=True)
        request(
            client,
            "post",
            "/auth/login",
            {200},
            {"username": name, "password": password},
        )
        request(
            client, "post", "/enrollments", {201}, {"edition": str(first.edition_id)}
        )
        return client

    with override_settings(ALLOWED_HOSTS=["testserver"], DEMO_MODE=True):
        assert not settings.IS_PRODUCTION
        a, b = student("aluna_t06"), student("aluno_t06")
        start = f"/chapters/{first.pk}/attempts"
        request(a, "post", f"/chapters/{second.pk}/attempts", {403}, {})
        request(a, "post", start, {403}, {}, csrf=False)
        original = request(a, "post", start, {201}, {})
        tokens = validate_open_demo(original)
        path = f"/attempts/{original['id']}"
        for resumed in (
            request(a, "post", start, {200}, {}),
            request(a, "get", path, {200}),
        ):
            assert (
                resumed["id"] == original["id"]
                and resumed["items"] == original["items"]
            )
            validate_open_demo(resumed)
        other = request(b, "post", start, {201}, {})
        validate_open_demo(other, previous_tokens=tokens)
        assert other["id"] != original["id"]
        request(b, "get", path, {404})
        item, another = original["items"][:2]
        answer_path = f"{path}/answers/{item['slot']}"
        answer = {
            "selected": item["options"][0]["id"],
            "confidence": None,
            "revision": item["revision"],
            "flagged": True,
        }
        request(b, "put", answer_path, {404}, answer)
        request(a, "put", answer_path, {403}, answer, csrf=False)
        for foreign in (another, other["items"][0]):
            request(
                a,
                "put",
                answer_path,
                {400, 422},
                dict(answer, selected=foreign["options"][0]["id"]),
            )
        request(a, "put", answer_path, {200}, answer)
        request(a, "put", answer_path, {409}, dict(answer, selected=None))
        saved = request(a, "get", path, {200})
        validate_open_demo(saved)
        expected = {**item, **answer, "revision": item["revision"] + 1}
        assert saved["items"] == [expected, *original["items"][1:]]
        assert (
            request(b, "get", f"/attempts/{other['id']}", {200})["items"]
            == other["items"]
        )
        print(
            "OK T06 | 2 contas | acesso, tokens, CSRF, retomada e conflito de revisão"
        )


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT / "apps/api"))
    os.environ.update(
        DJANGO_SETTINGS_MODULE="config.settings",
        DJANGO_ENV="test",
        DEMO_MODE="true",
        DATABASE_URL="sqlite:///:memory:",
        DJANGO_DB_ENGINE="sqlite",
        DJANGO_SQLITE_PATH=":memory:",
    )
    import django

    django.setup()
    exercise()
