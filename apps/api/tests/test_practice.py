from datetime import date, timedelta
from uuid import UUID

import pytest
from django.test import Client, override_settings

from modules.assessment.attempts.services import start
from modules.assessment.grading.models import Result
from modules.assessment.grading.services import submit
from modules.rewards.models import Evidence, Practice, XPEvent
from modules.rewards.practice import MODES, material, play, streak, summary

from .conftest import make_user, post_json
from .test_attempts import bank

URL = "/api/v1/me/practice"


def test_rest_skips_without_faking_activity():
    today = date(2026, 12, 28)
    days = {today, today - timedelta(days=3), today - timedelta(days=4)}
    assert streak(days, today, [5, 6]) == 3
    assert streak(days, today, []) == 1


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_practice_modes_are_independent():
    user, chapter, _ = bank()
    initial, _ = start(user, chapter.pk)
    submit(user, initial["id"], "reprovada", True)
    for mode in [*MODES, "daily"]:
        data = play(
            user, {"action": "start", "edition": chapter.edition_id, "mode": mode, "size": 4}
        )
        session = Practice.objects.get(pk=data["id"])
        items = material(session)
        for pos, item in enumerate(items):
            assert "review" not in data and set(data["options"][0]) == {"id", "text"}
            opt = next(
                o for o in item["options"] if o["credit"] == (0 if mode == "survival" else 100)
            )
            cmd = {
                "action": "answer",
                "session": session.pk,
                "position": pos,
                "selected": UUID(opt["id"]),
            }
            data = play(user, cmd)
            if "review" in data:
                assert play(user, cmd) == data
                break
        n = 3 if mode == "survival" else 4 if mode == "random" else MODES[mode]
        assert len(data["review"]) == n
        assert data["best"] == (0 if mode == "survival" else n)
    assert Result.objects.get().earned == 0
    assert Evidence.objects.count() == 20
    assert XPEvent.objects.get().delta == 100
    stats = summary(user)
    assert stats["daily"] and stats["streak"] == 1 and "Investigador" in stats["badges"]


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_resume_and_isolation():
    user, chapter, _ = bank()
    client = Client(enforce_csrf_checks=True)
    client.force_login(user)
    cmd = {"action": "start", "mode": "daily", "edition": str(chapter.edition_id)}
    assert post_json(client, URL, cmd, with_csrf=False).status_code == 403
    data = post_json(client, URL, cmd).json()["result"]
    assert post_json(client, URL, cmd).json()["result"] == data
    other = Client()
    other.force_login(make_user("outra_conta"))
    resume = {"action": "open", "session": data["id"]}
    assert post_json(other, URL, resume).status_code == 404
    assert post_json(client, URL, resume).json()["result"] == data
    start(user, chapter.pk)
    assert post_json(client, URL, resume).status_code == 409
    assert post_json(client, URL, {**resume, "action": "abandon"}).status_code == 200
    assert not client.get(URL).json()["result"]["history"]
