from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from django.test import Client, override_settings
from django.utils import timezone

from modules.assessment.attempts.models import Attempt
from modules.assessment.attempts.services import start
from modules.assessment.grading.models import GradedEvent, Result
from modules.assessment.grading.services import retry, submit
from modules.catalog.models import Chapter, Origin
from modules.insights.services import classification, summarize
from modules.questions.models import QuestionVersion
from modules.rewards.models import Evidence, XPEvent
from modules.rewards.services import level_for, process_event

from .conftest import make_user
from .test_attempts import bank
from .test_grading import fill


def test_level_and_evidence_thresholds():
    assert level_for(0)["remaining"] == 100
    assert level_for(99)["level"] == 1
    assert level_for(100)["level"] == 2
    assert level_for(495000)["level"] == 100
    assert level_for(1000000)["remaining"] == 0
    assert [
        classification(n, total)
        for n, total in [(0, 0), (4, 0), (5, 295), (5, 300), (5, 400), (5, 405)]
    ] == ["insufficient", "insufficient", "priority", "reinforce", "reinforce", "strength"]
    rows = [
        SimpleNamespace(
            item=SimpleNamespace(family_id=i % 5),
            credit=credit,
            confidence=certainty,
            observed_at=timezone.now(),
        )
        for i, (credit, certainty) in enumerate(
            [(0, 100), (75, 75), (50, 50), (20, 20), (100, None), (100, 100)]
        )
    ]
    summary = summarize(rows)
    assert summary["sample"] == 5 and summary["mean"] == 49
    assert summary["blind_spots"] == 1 and summary["precision"] == 20
    assert set(summary["confidence"].values()) == {1}


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_dashboard_history_replay_and_atomicity():
    user, chapter, enrollment = bank()
    client = Client()
    client.force_login(user)

    def get(path):
        response = client.get("/api/v1/me/" + path)
        assert response.status_code == 200
        return response.json()

    assert get("dashboard")["xp"] == 0
    assert all(row["state"] == "insufficient" for row in get("skills")["results"])
    first, _ = start(user, chapter.pk)
    attempt = fill(user, first, [100] * 20)
    with (
        patch("modules.assessment.grading.services.process_event", side_effect=RuntimeError),
        pytest.raises(RuntimeError),
    ):
        submit(user, attempt.pk, "submit")
    assert not Result.objects.exists() and not XPEvent.objects.exists()
    assert not enrollment.chapter_progress.exists()
    attempt.refresh_from_db()
    assert attempt.status == "in_progress"
    with (
        patch.object(XPEvent.objects, "bulk_create", side_effect=RuntimeError),
        pytest.raises(RuntimeError),
    ):
        submit(user, attempt.pk, "submit")
    assert not Evidence.objects.exists()
    assert not Result.objects.exists()
    assert not enrollment.chapter_progress.exists()
    submit(user, attempt.pk, "submit")
    event = GradedEvent.objects.get()
    assert event.processed_at
    submit(user, attempt.pk, "submit")
    process_event(event)
    assert XPEvent.objects.count() == 22
    assert Evidence.objects.count() == 20
    initial = get("dashboard")
    assert initial["xp"] == 1350
    assert initial["level"] == 5
    assert initial["recent"][0]["perfect"] == 20
    assert initial["chapters"][0]["mean"] == 100
    assert get("xp")["count"] == 22
    assert sum(r["sample"] for r in get("skills")["results"]) == 20
    assert {r["state"] for r in get("recommendations")["results"]} == {"strength"}
    second = Chapter.objects.get(edition=chapter.edition, position=2)
    new, _ = start(user, second.pk)
    fill(user, new, [0] * 20)
    submit(user, new["id"], "other")
    assert get("reviews")["count"] == 2
    page = get("reviews?page_size=1&page=2")
    assert page["results"][0]["id"] == str(attempt.pk)
    assert page["previous"] and not page["next"]
    assert get("dashboard")["attempts"] == 2
    assert get("dashboard")["passed"] == 1
    assert get("dashboard")["xp"] == 1350
    assert get("recommendations")["results"][0]["action"] == "blind"
    assert len(get("dashboard")["chapters"]) == 2
    Evidence.objects.update(observed_at=timezone.now() - timedelta(days=91))
    assert not get("recommendations")["results"]
    assert get("reviews")["count"] == 2
    with override_settings(DEMO_MODE=False):
        assert client.get("/api/v1/me/dashboard").status_code == 403
        assert client.get("/api/v1/me/reviews").status_code == 403
    client.force_login(make_user("conta_isolada"))
    assert get("dashboard")["xp"] == 0
    assert not get("skills")["results"]
    assert client.get(f"/api/v1/me/dashboard?edition={chapter.edition_id}").status_code == 404


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_twenty_repeated_families_only_award_once():
    user, chapter, _ = bank()
    qs = QuestionVersion.objects.filter(family__chapter=chapter)
    ids = list(qs.values_list("id", flat=True))
    qs.filter(pk__in=ids[20:]).update(state="retired")
    first, _ = start(user, chapter.pk)
    fill(user, first, [100] * 16 + [0] * 4)
    submit(user, first["id"], "primeira")
    second, _ = retry(user, first["id"])
    assert second["repeated"] == 20
    fill(user, second, [100] * 20)
    submit(user, second["id"], "segunda")
    assert XPEvent.objects.filter(rule="ideal", origin=Origin.DEMO).count() == 20
    assert Evidence.objects.count() == 40
    assert Attempt.objects.filter(status="graded").count() == 2
    assert XPEvent.objects.filter(rule="chapter").count() == 1
