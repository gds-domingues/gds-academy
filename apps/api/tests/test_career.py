from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest
from django.db import connection, connections
from django.test import Client, override_settings

from modules.assessment.attempts.models import Attempt
from modules.assessment.grading.models import Result
from modules.career.models import Grant
from modules.career.services import command
from modules.labs.models import LabRun
from modules.labs.services import grade, steps

from .conftest import make_user, post_json
from .test_attempts import bank

URL = "/api/v1/me/career"
CHECK = "/api/v1/verify"


def complete(chapter, entry):
    attempt = Attempt.objects.create(
        enrollment=entry, chapter=chapter, status="graded", policy={}, selection={}
    )
    Result.objects.create(
        attempt=attempt, earned=1675, possible=2000, perfect_count=12, passed=True, completed=True
    )


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_preview_privacy_verification_and_revocation():
    user, chapter, entry = bank()
    student = Client(enforce_csrf_checks=True)
    student.force_login(user)
    other = Client()
    other.force_login(make_user("outra"))
    visitor = Client()
    req = {"edition": str(entry.edition_id), "name": "Pessoa Sintética"}
    assert post_json(student, URL, {**req, "action": "preview"}).status_code == 409
    assert post_json(student, URL, {**req, "action": "preview"}, with_csrf=False).status_code == 403
    complete(chapter, entry)
    lab = LabRun.objects.create(enrollment=entry, scenario="message", variant="")
    lab.choices = [correct for _, correct, _ in steps(lab)]
    grade(lab)
    lab.save()
    for data in [req, {"edition": req["edition"], "lab": str(lab.pk)}]:
        preview = post_json(student, URL, {**data, "action": "preview"}).json()["result"]
        issue = {**data, "action": "issue", "preview": preview["preview"]}
        assert post_json(student, URL, issue).status_code == 400
        issue["consent"] = True
        assert post_json(student, URL, {**issue, "preview": "invalid"}).status_code == 409
        assert post_json(other, URL, issue).status_code == 404
        grant = post_json(student, URL, issue).json()["result"]["grant"]
        assert post_json(student, URL, issue).json()["result"]["grant"] == grant
        code = {"code": grant["code"]}
        response = post_json(visitor, CHECK, code)
        assert response.status_code == 200 and "no-store" in response.headers["Cache-Control"]
        public = response.json()["result"]
        assert public.pop("date")
        assert public == preview["public"]
        if data == req:
            assert set(public) == {"demo", "kind", "outcome"}
            assert grant["private"]["name"] == req["name"] and grant["private"]["labs"]
        else:
            assert set(public) == {"demo", "kind", "outcome", "activity", "skill", "evidence"}
            assert len(public["evidence"]) == 6
        entry.is_active = False
        entry.save()
        assert post_json(visitor, CHECK, code).status_code == 404
        entry.is_active = True
        entry.save()
        revoke = {"action": "revoke", "id": grant["id"]}
        assert post_json(other, URL, revoke).status_code == 404
        for _ in range(2):
            assert post_json(student, URL, revoke).status_code == 200
        assert post_json(visitor, CHECK, code).status_code == 404
        assert post_json(student, URL, issue).status_code == 409
        second = post_json(student, URL, {**data, "action": "preview"}).json()["result"]
        issued = post_json(student, URL, {**issue, "preview": second["preview"]}).json()["result"][
            "grant"
        ]
        assert issued["code"] != code["code"]
        assert post_json(visitor, CHECK, code).status_code == 404
        assert post_json(student, URL, {**revoke, "id": issued["id"]}).status_code == 200
    assert not student.get(URL).json()["result"]["grants"]


@pytest.mark.django_db(transaction=True)
@override_settings(DEMO_MODE=True)
def test_concurrent_issue():
    if connection.vendor != "postgresql":
        pytest.skip("Requer bloqueio de linha")
    user, chapter, entry = bank()
    complete(chapter, entry)
    data = {"edition": entry.edition_id, "name": "Estudante"}
    preview = command(user, {**data, "action": "preview"})
    barrier = Barrier(2)

    def issue(_):
        try:
            barrier.wait(timeout=10)
            return command(
                user, {**data, "action": "issue", "preview": preview["preview"], "consent": True}
            )["grant"]["code"]
        finally:
            connections.close_all()

    with ThreadPoolExecutor(2) as pool:
        assert len(set(pool.map(issue, range(2)))) == 1
    assert Grant.objects.count() == 1
