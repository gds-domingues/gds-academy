import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier

import pytest
from django.db import connection, connections
from django.test import Client, override_settings

from base.exceptions import APIError
from modules.assessment.attempts.models import Attempt
from modules.assessment.attempts.services import items_for, save, start
from modules.assessment.grading.models import GradedEvent, Result, Submission
from modules.assessment.grading.services import report, retry, submit, totals
from modules.catalog.models import Chapter, ChapterUnlock
from modules.catalog.services import enroll
from modules.progress.models import ChapterProgress, CourseCompletion
from modules.rewards.models import XPEvent

from .conftest import make_user, post_json
from .test_attempts import bank

VECTORS = json.loads(
    next(
        parent / "ops" / "vectors.json"
        for parent in Path(__file__).resolve().parents
        if (parent / "ops" / "vectors.json").exists()
    ).read_text(encoding="utf8")
)


def fill(user, data, credits):
    attempt = Attempt.objects.get(pk=data["id"])
    for item, credit in zip(items_for(attempt), credits, strict=True):
        if credit is None:
            continue
        choices = item.choices()
        token = next(t for t, key in item.options if choices[key].score == credit)
        save(user, attempt.pk, item.slot, {"selected": token, "revision": 0, "confidence": 100})
    return attempt


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_persisted_vectors_and_progress():
    _, chapter, _ = bank()
    for case in VECTORS["cases"]:
        user = make_user("vetor_" + case["id"])
        enrollment, _ = enroll(user, chapter.edition_id)
        initial, _ = start(user, chapter.pk)
        credits = [
            credit
            for credit, n in zip(VECTORS["credits"], case["counts"], strict=True)
            for _ in range(n)
        ] + [None] * case.get("unanswered", 0)
        attempt = fill(user, initial, credits)
        with pytest.raises(APIError) as premature:
            report(attempt)
        assert premature.value.status_code == 409
        if None in credits:
            with pytest.raises(APIError) as blank:
                submit(user, attempt.pk, "envio")
            assert blank.value.code == "confirm_blank"
            assert not Result.objects.filter(attempt=attempt).exists()
        client = Client(enforce_csrf_checks=True)
        client.force_login(user)
        response = post_json(
            client,
            f"/api/v1/attempts/{attempt.pk}/submit",
            {"confirm_blank": True},
            HTTP_IDEMPOTENCY_KEY="envio",
        )
        assert response.status_code == 200
        result = response.json()
        assert result == client.get(f"/api/v1/attempts/{attempt.pk}/result").json()
        assert submit(user, attempt.pk, "envio", True) == result
        assert result["earned"] == case["earned"]
        assert result["percent"] == case["percent"]
        assert result["passed"] == case["passed"]
        assert result["perfect_count"] == case["ideal"]
        assert [row["credit"] for row in result["items"]] == [c or 0 for c in credits]
        saved = Result.objects.get(attempt=attempt)
        assert saved.earned == case["earned"] and saved.passed == case["passed"]
        assert GradedEvent.objects.filter(result=saved).count() == 1
        assert enrollment.chapter_progress.get().attempts == 1
        assert enrollment.unlocks.filter(chapter__position=2).count() == int(case["passed"])
        with pytest.raises(APIError):
            submit(user, attempt.pk, "envio", False)
        with pytest.raises(APIError):
            save(user, attempt.pk, 1, {"selected": None, "revision": 1})
        if case["passed"]:
            with pytest.raises(APIError):
                retry(user, attempt.pk)
        if case["id"] == "sum-2000":
            last = Chapter.objects.get(edition=chapter.edition, position=2)
            final, _ = start(user, last.pk)
            fill(user, final, [100] * 20)
            with pytest.raises(APIError):
                submit(user, final["id"], "envio", True)
            assert submit(user, final["id"], "fim")["completed"]
            assert CourseCompletion.objects.filter(enrollment=enrollment).count() == 1
        if case["id"] == "sum-1600":
            second, created = retry(user, attempt.pk)
            assert created and retry(user, attempt.pk) == (second, False)
            assert not {q["stem"] for q in second["items"]}.intersection(
                q["stem"] for q in initial["items"]
            )
            fill(user, second, [100] * 16 + [20] + [0] * 3)
            assert submit(user, second["id"], "repetir")["passed"]
            assert enrollment.chapter_progress.get().attempts == 2
            assert enrollment.unlocks.filter(chapter__position=2).count() == 1


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_http_grading_guardrails():
    user, chapter, _ = bank()
    data, _ = start(user, chapter.pk)
    c = Client(enforce_csrf_checks=True)
    c.force_login(user)
    base = "/api/v1/attempts/" + data["id"]
    assert c.get(base + "/result").status_code == 409
    assert post_json(c, base + "/submit", {"confirm_blank": True}).status_code == 400
    headers = {"HTTP_IDEMPOTENCY_KEY": "meu-envio"}
    for invalid in [{"earned": 2000}, {"confirm_blank": "true"}, {"passed": True}]:
        assert post_json(c, base + "/submit", invalid, **headers).status_code == 400
    assert post_json(c, base + "/submit", {}, **headers).status_code == 409
    sent = post_json(c, base + "/submit", {"confirm_blank": True}, **headers)
    assert sent.status_code == 200
    assert sent.json()["earned"] == 0
    assert sent.json() == c.get(base + "/result").json()
    assert sent.json()["items"][0]["options"][0]["rationale"]
    assert post_json(c, base + "/retry", {}).status_code == 201
    other = make_user("outro_resultado")
    enroll(other, chapter.edition_id)
    c.force_login(other)
    assert c.get(base + "/result").status_code == 404
    assert post_json(c, base + "/retry", {}).status_code == 404
    assert post_json(c, base + "/submit", {}, **headers).status_code == 404


@pytest.mark.django_db(transaction=True)
@override_settings(DEMO_MODE=True)
def test_concurrent_submit():
    if connection.vendor != "postgresql":
        pytest.skip("Requer bloqueio de linhas do PostgreSQL")
    user, chapter, enrollment = bank()
    initial, _ = start(user, chapter.pk)
    attempt = fill(user, initial, [100] * 16 + [20] + [0] * 3)
    barrier = Barrier(2, timeout=12)

    def close_once():
        try:
            barrier.wait()
            return submit(user, attempt.pk, "mesma-chave")
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        a, b = [f.result(timeout=30) for f in [pool.submit(close_once), pool.submit(close_once)]]
    assert a == b and a["passed"]
    assert Result.objects.count() == Submission.objects.count() == GradedEvent.objects.count() == 1
    assert ChapterUnlock.objects.filter(enrollment=enrollment, chapter__position=2).count() == 1
    assert ChapterProgress.objects.get().attempts == 1
    assert XPEvent.objects.filter(rule="chapter").count() == 1
    assert XPEvent.objects.filter(rule="ideal").count() == 16


def test_strict_mode():
    assert (
        totals(
            [75] * 19 + [100],
            {"size": 20, "possible": 2000, "threshold_exclusive": 80},
            strict=True,
        )["earned"]
        == 100
    )


def test_all_reachable_totals():
    examples = {0: []}
    for _ in range(20):
        examples = {
            n + v: [*choices, v] for n, choices in examples.items() for v in (0, 20, 50, 75, 100)
        }
    policy = {"size": 20, "possible": 2000, "threshold_exclusive": 80}
    assert len(examples) == 360
    for n, credits in examples.items():
        outcome = totals(credits, policy)
        assert outcome["passed"] == (n > 1600)
        assert outcome["earned"] == n
        assert outcome["perfect_count"] == credits.count(100)
