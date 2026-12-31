from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from unittest.mock import patch

import pytest
from django.db import connection, connections
from django.test import Client, override_settings
from django.utils import timezone

from base.exceptions import APIError
from modules.assessment.attempts.services import start
from modules.exams.formats import build_pbq, credit
from modules.exams.guards import require_study
from modules.exams.models import Simulation
from modules.exams.services import command, estimate
from modules.exams.tasks import expire
from modules.rewards.models import Evidence, XPEvent

from .conftest import make_user, post_json
from .test_attempts import bank

URL = "/api/v1/me/exams"


def create(user, entry):
    return command(user, {"action": "start", "edition": entry.edition_id, "blueprint": "v1"})


def test_formats_and_preliminary():
    items = build_pbq()
    assert len(items) == 5
    for q in items:
        assert credit(q, q["key"]) == 100
        assert credit(q, []) == 0
    assert credit(items[0], items[0]["key"][::-1]) == 33
    assert credit(items[1], items[1]["key"][::-1]) == 100
    assert credit(items[2], items[2]["key"][::-1]) == 33
    assert estimate([100] * 3, [90], [100] * 10, [], [100] * 20, [100] * 3)["total"] is None
    result = estimate([80, 90, 100], [90], [100] * 10, [50], [100] * 20, [100] * 3)
    assert result["parts"][3] == 80 and result["total"] == 87.5


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_strict_secret_expiry():
    user, chapter, entry = bank()
    client = Client(enforce_csrf_checks=True)
    client.force_login(user)
    opening = {"action": "start", "edition": str(entry.edition_id), "blueprint": "v1"}
    assert post_json(client, URL, opening, with_csrf=False).status_code == 403
    exam = post_json(client, URL, opening).json()["result"]
    assert not exam["result"] and len(exam["questions"]) == 15
    assert all(set(q) == {"kind", "fields", "options", "stem"} for q in exam["questions"])
    assert post_json(client, URL, opening).json()["result"]["questions"] == exam["questions"]
    with pytest.raises(APIError):
        require_study(entry)
    with pytest.raises(APIError):
        start(user, chapter.pk)
    other = Client()
    other.force_login(make_user("simulado_alheio"))
    assert post_json(other, URL, {"action": "open", "id": exam["id"]}).status_code == 404
    row = Simulation.objects.get(pk=exam["id"])
    payload = {
        "action": "save",
        "id": exam["id"],
        "revision": 0,
        "position": 0,
        "flagged": True,
        "choices": row.questions[0]["key"],
    }
    invalid = {
        **payload,
        "position": 11,
        "choices": [o["id"] for o in row.questions[11]["options"]],
    }
    assert post_json(client, URL, invalid).status_code == 400
    saved = post_json(client, URL, payload).json()["result"]
    assert saved["answers"]["0"]["flagged"] and saved["revision"] == 1
    assert post_json(client, URL, payload).status_code == 409
    Simulation.objects.filter(pk=row.pk).update(deadline=timezone.now() - timedelta(seconds=1))
    late = post_json(
        client, URL, {**payload, "position": 1, "revision": 1, "choices": row.questions[1]["key"]}
    ).json()["result"]
    assert late["result"]["earned"] == 100 and not late["result"]["timely"]
    assert len(late["answers"]) == 1 and late["finished"] == late["deadline"]
    assert not Evidence.objects.exists() and not XPEvent.objects.exists()
    assert client.get(URL).json()["result"]["editions"][0]["preliminary"]
    new = create(user, entry)
    fresh = Simulation.objects.get(pk=new["id"])
    assert not {q["family"] for q in row.questions[:10]} & {
        q["family"] for q in fresh.questions[:10]
    }
    Simulation.objects.filter(pk=fresh.pk).update(deadline=timezone.now())
    expire()
    expire()
    fresh.refresh_from_db()
    assert fresh.finished and fresh.result["earned"] == 0 and fresh.revision == 1


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_matrix_and_rollback():
    user, _, entry = bank()
    with (
        override_settings(EXAM_BLUEPRINTS={"v1": {"minutes": 1, "matrix": {"easy": 90}}}),
        pytest.raises(APIError),
    ):
        create(user, entry)
    assert not Simulation.objects.exists()
    exam = create(user, entry)
    finish = {"action": "finish", "id": exam["id"], "revision": 0}
    with (
        patch("modules.exams.services.public", side_effect=RuntimeError),
        pytest.raises(RuntimeError),
    ):
        command(user, finish)
    assert Simulation.objects.get().finished is None
    assert command(user, finish)["result"] == command(user, finish)["result"]
    assert Simulation.objects.get().revision == 1


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_exact_deadline_and_study_channels():
    from modules.assessment.grading.services import submit

    user, chapter, entry = bank()
    client = Client()
    client.force_login(user)
    initial, _ = start(user, chapter.pk)
    submit(user, initial["id"], "capitulo", True)
    report = "/api/v1/attempts/" + str(initial["id"]) + "/result"
    assert client.get(report).status_code == 200
    assert len(client.get("/api/v1/me/memory").json()["cards"]) == 20
    exercise = {"edition": str(entry.edition_id), "action": "start", "mode": "daily"}
    old = post_json(client, "/api/v1/me/practice", exercise).json()["result"]
    exam = create(user, entry)
    assert client.get(report).status_code == 409
    assert not client.get("/api/v1/me/memory").json()["cards"]
    assert (
        post_json(
            client, "/api/v1/me/practice", {"action": "open", "session": old["id"]}
        ).status_code
        == 409
    )
    row = Simulation.objects.get(pk=exam["id"])
    answer = {
        "action": "save",
        "id": row.pk,
        "flagged": False,
        "revision": 0,
        "position": 0,
        "choices": row.questions[0]["key"],
    }
    with patch("django.utils.timezone.now", return_value=row.deadline - timedelta(microseconds=1)):
        assert command(user, answer)["revision"] == 1
    with patch("django.utils.timezone.now", return_value=row.deadline):
        closed = command(
            user, {**answer, "revision": 1, "position": 1, "choices": row.questions[1]["key"]}
        )
        assert closed["result"]["earned"] == 100 and not closed["result"]["timely"]
    assert client.get(report).status_code == 200
    assert len(client.get("/api/v1/me/memory").json()["cards"]) == 20


@pytest.mark.django_db(transaction=True)
@override_settings(DEMO_MODE=True)
def test_simultaneous_finish():
    if connection.vendor != "postgresql":
        pytest.skip("Requer PostgreSQL")
    user, _, entry = bank()
    exam = create(user, entry)
    barrier = Barrier(2, timeout=12)

    def finish():
        try:
            barrier.wait()
            return command(user, {"action": "finish", "id": exam["id"], "revision": 0})["result"]
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        a, b = [task.result(timeout=30) for task in [pool.submit(finish), pool.submit(finish)]]
    assert a == b and Simulation.objects.get().revision == 1
