"""Verificação pela origem do Caddy. Execute no contêiner da API de demonstração."""

import json
import os
import secrets
import sys
from http.cookiejar import CookieJar
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, ProxyHandler, Request, build_opener

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.conf import settings
from modules.accounts.models import Organization, User
from modules.catalog.models import Edition, Origin


class Session:
    def __init__(self):
        self.opener = build_opener(ProxyHandler({}), HTTPCookieProcessor(CookieJar()))

    def request(self, path, expected=200, data=None, csrf=True, method=None, key=None):
        headers = {"Host": "127.0.0.1:8080", "Accept": "application/json"}
        if key:
            headers["Idempotency-Key"] = key
        body = None
        if data is not None:
            body = json.dumps(data).encode()
            headers.update(
                {"Content-Type": "application/json", "Origin": "http://127.0.0.1:8080"}
            )
            if csrf:
                headers["X-CSRFToken"] = self.request("/auth/csrf")["csrf_token"]
        req = Request(
            "http://proxy/api/v1" + path, data=body, headers=headers, method=method
        )
        try:
            result = self.opener.open(req, timeout=10)
        except HTTPError as error:
            result = error
        with result:
            assert result.status == expected, (path, result.status, expected)
            assert "no-store" in result.headers["Cache-Control"]
            return json.load(result) if expected != 204 else None


def exercise_attempts(a, b, chapters):
    start = "/chapters/" + chapters[0]["id"] + "/attempts"
    a.request("/chapters/" + chapters[1]["id"] + "/attempts", 403, {})
    attempt = a.request(start, 201, {})
    assert attempt == a.request(start, 200, {})
    path = "/attempts/" + attempt["id"]
    assert a.request(path) == attempt
    b.request(path, 404)
    another = b.request(start, 201, {})

    def tokens(data):
        assert len(data["items"]) == 20
        assert len({item["stem"] for item in data["items"]}) == 20
        values = set()
        for item in data["items"]:
            assert set(item) == {
                "slot",
                "revision",
                "stem",
                "options",
                "selected",
                "confidence",
                "flagged",
            }
            assert len(item["options"]) == 5
            for option in item["options"]:
                assert set(option) == {"id", "text"}
                values.add(option["id"])
        assert len(values) == 100
        return values

    assert tokens(attempt).isdisjoint(tokens(another))
    answer = {
        "revision": 0,
        "selected": attempt["items"][0]["options"][0]["id"],
        "flagged": True,
    }
    target = path + "/answers/1"
    b.request(target, 404, answer, method="PUT")
    a.request(target, 403, answer, csrf=False, method="PUT")
    saved = a.request(target, 200, answer, method="PUT")
    a.request(target, 409, answer, method="PUT")
    assert saved["revision"] == 1 and saved["selected"] == answer["selected"]
    assert a.request(path)["items"] == [saved, *attempt["items"][1:]]
    print("OK T06 via Caddy | 2 provas, 200 tokens opacos, gravação e conflito.")
    if "--grading" in sys.argv:
        exercise_grading(a, b, chapters, a.request(path))


def exercise_grading(a, b, chapters, attempt):
    # O oráculo lê apenas o lote sintético empacotado, no processo local de teste.
    from modules.questions.demo import DATA_DIR, DEMO_FILES, load_demo_rows

    rows = load_demo_rows(DATA_DIR / DEMO_FILES[1])
    scores = {r["stem"]: {o["score"]: o["text"] for o in r["options"]} for r in rows}
    amounts = {
        r["stem"]: 10 if r["difficulty"] in ("easy", "medium") else 25 for r in rows
    }
    xp = 0
    second = "/chapters/" + chapters[1]["id"]
    old = {item["stem"] for item in attempt["items"]}
    for expected, points in [
        (1600, [100] * 16 + [0] * 4),
        (1605, [100] * 14 + [75, 50] + [20] * 4),
    ]:
        path = "/attempts/" + attempt["id"]
        a.request(path + "/result", 409)
        if expected == 1605:
            assert old.isdisjoint(item["stem"] for item in attempt["items"])
        for item, credit in zip(attempt["items"], points, strict=True):
            if credit == 100:
                xp += amounts[item["stem"]]
            text = scores[item["stem"]][credit]
            token = next(o["id"] for o in item["options"] if o["text"] == text)
            a.request(
                path + f"/answers/{item['slot']}",
                200,
                {"revision": item["revision"], "selected": token, "confidence": 100},
                method="PUT",
            )
        key = secrets.token_hex(16)
        sent = a.request(path + "/submit", 200, {}, key=key)
        assert sent == a.request(path + "/submit", 200, {}, key=key)
        if "--rewards" in sys.argv:
            xp += 500 if expected > 1600 else 0
            assert a.request("/me/dashboard")["xp"] == xp
            assert b.request("/me/dashboard")["xp"] == 0
        assert sent == a.request(path + "/result")
        b.request(path + "/result", 404)
        assert sent["earned"] == expected and sent["percent"] == expected / 20
        assert sent["passed"] == (expected > 1600)
        assert len(sent["items"]) == 20 and all(
            o["rationale"] for q in sent["items"] for o in q["options"]
        )
        b.request(second, 403)
        if expected == 1600:
            a.request(second, 403)
            attempt = a.request(path + "/retry", 201, {})
        else:
            a.request(second, 200)
            a.request(path + "/retry", 409, {})
    print(
        "OK T07 via Caddy | 1600 bloqueia, 20 inéditas, 1605 libera somente a conta A."
    )
    if "--rewards" in sys.argv:
        assert a.request("/me/reviews")["count"] == 2
        assert b.request("/me/reviews")["count"] == 0
        assert a.request("/me/xp")["count"] == 31
        skills = a.request("/me/skills")["results"]
        assert sum(row["sample"] for row in skills) == 40
        assert sum(row["blind_spots"] for row in skills) == 10
        assert a.request("/me/recommendations")["results"][0]["action"] == "blind"
        print("OK T08 via Caddy | 31 créditos únicos, 40 famílias e histórico isolado.")


def main():
    if not settings.DEMO_MODE or settings.IS_PRODUCTION:
        raise SystemExit("Requer ambiente isolado de demonstração.")
    users = []
    orgs = []
    sessions = []
    try:
        for _ in range(2):
            password = secrets.token_urlsafe(24)
            user = User.objects.create_user(f"smoke_{secrets.token_hex(10)}", password)
            users.append(user)
            orgs.append(user.memberships.get().organization_id)
            session = Session()
            sessions.append(session)
            credentials = {"username": user.username, "password": password}
            session.request("/me", 401)
            session.request("/auth/login", 403, credentials, csrf=False)
            assert session.request("/auth/login", data=credentials)["id"] == str(
                user.pk
            )
            assert session.request("/me")["organization"]["id"] == str(orgs[-1])
        assert orgs[0] != orgs[1]
        a, b = sessions
        courses = a.request("/courses")["results"]
        editions = [
            c["editions"][0]["id"] for c in courses if c["origin"] == Origin.DEMO
        ]
        assert len(set(editions)) >= 2
        first = str(Edition.objects.get(book__slug="seguranca-mais-guia-demo").pk)
        assert first in editions
        second = next(e for e in editions if e != first)
        data = {"edition": first}
        a.request("/enrollments", 403, data, csrf=False)
        enrollment = a.request("/enrollments", 201, data)
        assert a.request("/enrollments", 200, data)["id"] == enrollment["id"]
        a.request(f"/editions/{second}/chapters", 403)
        chapters = a.request(f"/editions/{first}/chapters")["results"]
        assert [ch["locked"] for ch in chapters[:2]] == [False, True]
        for index, chapter in enumerate(chapters[:2]):
            path = "/chapters/" + chapter["id"]
            b.request(path, 403)
            result = a.request(path, 403 if index else 200)
            if index:
                assert result["code"] == "chapter_locked"
        assert b.request("/enrollments", 201, data)["id"] != enrollment["id"]
        if "--attempts" in sys.argv or "--grading" in sys.argv:
            exercise_attempts(a, b, chapters)
        for session in sessions:
            session.request("/auth/logout", 204, {})
            session.request("/me", 401)
        print(
            "OK: sessões, CSRF, duas contas, duas edições, matrícula e capítulo bloqueado."
        )
    finally:
        for user in users:
            user.delete()
        Organization.objects.filter(
            pk__in=orgs, is_demo=True, memberships__isnull=True
        ).delete()


if __name__ == "__main__":
    main()
