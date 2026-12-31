from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from threading import Barrier
from unittest.mock import patch

import pytest
from django.db import connection, connections
from django.test import Client, override_settings
from django.utils import timezone

from modules.adaptive.planner import plan
from modules.assessment.attempts.services import start
from modules.assessment.grading.services import retry, submit
from modules.insights.services import classification
from modules.memory.models import Recall
from modules.memory.services import local_day, next_stage, overview, update
from modules.rewards.models import Evidence, XPEvent

from .conftest import make_user, post_json
from .test_attempts import bank
from .test_grading import fill

URL = "/api/v1/me/memory"


def test_stages_and_clock():
    with patch("django.utils.timezone.now", return_value=datetime(2026, 3, 8, 2, tzinfo=UTC)):
        assert local_day("America/Sao_Paulo") == date(2026, 3, 7)
        assert local_day("Asia/Tokyo") == date(2026, 3, 8)
    assert [next_stage(n, "sure", 100) for n in range(7)] == [1, 2, 3, 4, 5, 6, 6]
    assert [next_stage(4, r, 100) for r in ["again", "hard", "unsure", "sure"]] == [0, 4, 4, 5]
    assert next_stage(4, "sure", 75) == 0
    assert classification(4, 400) == "insufficient"
    assert classification(5, 400) == "reinforce"


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_calendar_pauses_and_access():
    user, chapter, _ = bank()
    client = Client(enforce_csrf_checks=True)
    client.force_login(user)
    initial = client.get(URL).json()
    today = date.fromisoformat(initial["today"])
    assert not initial["cards"] and initial["retention"] is None
    assert all(
        s["reason"] and s["source"] and s["chapter"] == str(chapter.pk)
        for s in initial["suggestions"]
    )
    target = (today + timedelta(days=90)).isoformat()
    config = {
        "action": "configure",
        "target": target,
        "minutes": 45,
        "focus": True,
        "zone": "America/Sao_Paulo",
        "rest": [today.weekday()],
    }
    assert post_json(client, URL, config, with_csrf=False).status_code == 403
    assert post_json(client, URL, {**config, "zone": "../private"}).status_code == 400
    assert post_json(client, URL, {"action": "review"}).status_code == 400
    data = post_json(client, URL, config).json()
    assert data["focus"] and data["rest"] == config["rest"]
    days = data["calendar"]["days"]
    assert len(days) == 90 and not days[0]["activities"]
    assert days[1]["reserve_minutes"] >= 9
    source = data["suggestions"][0]["source"]
    for action in ("ignore", "postpone"):
        payload = {"action": action, "source": source, "resume": target}
        data = post_json(client, URL, payload).json()
        assert source in data["pauses"]
        assert all(s["source"] != source for s in data["suggestions"])
        assert not post_json(client, URL, {"action": "resume"}).json()["pauses"]


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_recall_retry_and_notebook():
    user, chapter, enrollment = bank()
    data, _ = start(user, chapter.pk)
    attempt = fill(user, data, [0, 75] + [100] * 14 + [0] * 4)
    attempt.items.filter(slot=3).update(confidence=20)
    result = submit(user, attempt.pk, "primeira")
    client = Client(enforce_csrf_checks=True)
    client.force_login(user)
    before = client.get(URL).json()
    assert len(before["cards"]) == 20 and not before["due"]
    assert sum(c["uncertain"] for c in before["cards"]) == 1
    assert sum(c["blind"] for c in before["cards"]) == 6
    c = next(c for c in before["cards"] if c["credit"] == 75)
    right = next(o for o in c["options"] if o["text"] == c["ideal"])
    command = {
        "action": "review",
        "card": c["id"],
        "rating": "sure",
        "revision": 0,
        "selected": right["id"],
    }
    assert post_json(client, URL, command).status_code == 409
    note = {"action": "note", "card": c["id"], "cause": "Confundi as etapas."}
    assert post_json(client, URL, note).status_code == 200
    Evidence.objects.filter(item__attempt=attempt).update(
        observed_at=timezone.now() - timedelta(days=3)
    )
    after = post_json(client, URL, command).json()
    assert after["coverage"] == 5 and after["retention"] == 100 and after["due"] == 19
    reviewed = next(r for r in after["cards"] if r["id"] == c["id"])
    assert reviewed["cause"] == note["cause"] and reviewed["credit"] == 75
    assert reviewed["due"] == (date.fromisoformat(after["today"]) + timedelta(days=3)).isoformat()
    assert post_json(client, URL, command).json() == after
    assert post_json(client, URL, {**command, "rating": "hard"}).status_code == 409
    assert Recall.objects.count() == 1
    assert XPEvent.objects.filter(rule="recovery", delta=30).count() == 1
    assert not XPEvent.objects.filter(rule="recall").exists()
    Evidence.objects.filter(item__attempt=attempt).exclude(pk=c["id"]).update(
        observed_at=timezone.now()
    )
    last = next(r for r in before["cards"] if r["credit"] == 0)
    Evidence.objects.filter(pk=last["id"]).update(observed_at=timezone.now() - timedelta(days=2))
    remaining = {
        **command,
        "card": last["id"],
        "selected": last["options"][0]["id"],
        "rating": "hard",
    }
    for _ in range(2):
        assert post_json(client, URL, remaining).status_code == 200
    assert XPEvent.objects.filter(rule="recall", delta=50).count() == 1
    attempt.refresh_from_db()
    assert attempt.result.earned == result["earned"] == 1475
    other = Client()
    other.force_login(make_user("outra_pessoa"))
    assert post_json(other, URL, note).status_code == 404
    assert not other.get(URL).json()["cards"]
    retry(user, attempt.pk)
    assert not overview(user)["cards"]
    assert post_json(client, URL, command).status_code == 404
    enrollment.is_active = False
    enrollment.save()
    assert not overview(user)["skills"]


@pytest.mark.parametrize("days", [-1, 0, 1, 7, 90])
@pytest.mark.parametrize("minutes", [5, 15, 45, 60])
def test_calendar_conserves_work(days, minutes):
    start_day = date(2026, 12, 28)
    topics = [
        {"title": str(i), "minutes": t, "reason": "Prática"}
        for i, t in enumerate([5, 77, 45, 180, 17])
    ]
    result = plan(start_day, start_day + timedelta(days=days), minutes, [0, 6], topics)
    assert len(result["days"]) == max(days, 0)
    titles = []
    total = 0
    for day in result["days"]:
        activities = day["activities"]
        if date.fromisoformat(day["date"]).weekday() in (0, 6):
            assert not activities
            continue
        assert day["reserve_minutes"] >= minutes // 5
        used = sum(a["minutes"] for a in activities)
        assert used + day["reserve_minutes"] <= minutes
        assert all(a["minutes"] > 0 and a["reason"] for a in activities)
        titles.extend(a["title"] for a in activities)
        total += used
    assert titles == sorted(titles)
    assert total + result["overflow_minutes"] == 324
    if days == 90 and minutes >= 15:
        assert total == 324


@pytest.mark.django_db(transaction=True)
@override_settings(DEMO_MODE=True)
def test_two_tabs_review_once():
    if connection.vendor != "postgresql":
        pytest.skip("Requer bloqueio de linha")
    user, chapter, _ = bank()
    data, _ = start(user, chapter.pk)
    submit(user, data["id"], "cartoes", True)
    Evidence.objects.filter(item__attempt_id=data["id"]).update(
        observed_at=timezone.now() - timedelta(days=2)
    )
    row = Evidence.objects.get(item__attempt_id=data["id"], item__slot=1)
    command = {
        "action": "review",
        "card": row.pk,
        "revision": 0,
        "rating": "hard",
        "selected": row.item.options[0][0],
    }
    from uuid import UUID

    command["selected"] = UUID(command["selected"])
    barrier = Barrier(2, timeout=10)

    def respond():
        try:
            barrier.wait()
            update(user, command)
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        tasks = [pool.submit(respond) for _ in range(2)]
        for task in tasks:
            task.result(timeout=30)
    assert Recall.objects.filter(evidence=row).count() == 1
