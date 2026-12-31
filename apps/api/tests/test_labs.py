from datetime import timedelta
from types import SimpleNamespace

import pytest
from django.test import Client, override_settings
from django.utils import timezone

from modules.insights.intelligence import applied
from modules.labs.models import LabRun
from modules.labs.services import recent_scores, steps
from modules.rewards.models import XPEvent

from .conftest import make_user, post_json
from .test_attempts import bank

URL = "/api/v1/me/labs"


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_all_cases():
    user, _, entry = bank()
    c = Client(enforce_csrf_checks=True)
    c.force_login(user)
    other = Client()
    other.force_login(make_user("visitante"))

    def send(**data):
        response = post_json(c, URL, data)
        assert response.status_code == 200, response.content
        return response.json()["result"]

    cases = c.get(URL).json()["result"]["cases"]
    assert len(cases) == 5
    for scenario, variant in [
        ("login", "confirm"),
        ("login", "deny"),
        ("message", ""),
        ("access", ""),
        ("recovery", ""),
        ("vendor", ""),
    ]:
        d = {"action": "start", "scenario": scenario, "edition": str(entry.edition_id)}
        if variant:
            d["variant"] = variant
        run = send(**d)
        assert not run["report"] and all("reason" not in s for s in run["steps"])
        pk = run["id"]
        assert send(**d) == run
        assert post_json(other, URL, {"action": "open", "id": pk}).status_code == 404
        assert post_json(c, URL, {"action": "finish", "id": pk, "revision": 0}).status_code == 409
        assert post_json(c, URL, {**d, "score": 100}).status_code == 400
        for i, (_, answer, _) in enumerate(steps(LabRun.objects.get(pk=pk))):
            request = {"action": "choose", "id": pk, "step": i, "choice": answer, "revision": i}
            run = send(**request)
            if i == 0:
                assert post_json(c, URL, request).status_code == 409
            if i == 3 and variant:
                decision = run["steps"][i]["options"][answer]
                assert ("monitorar" if variant == "confirm" else "Escalar") in decision
        assert send(action="open", id=pk) == run
        done = send(action="finish", id=pk, revision=6)
        assert done == send(action="finish", id=pk, revision=6)
        report = done["report"]
        assert report["score"] == 100 and report["passed"]
        assert [d["weight"] for d in report["details"]] == [20, 25, 15, 20, 10, 10]
        assert all(d["reason"] for d in report["details"])
        assert str(user.pk) not in str(report) and "DEMO-A" not in str(report)
    assert list(XPEvent.objects.values_list("delta", flat=True)) == [750] * 5
    assert recent_scores(entry) == [100] * 5
    new = send(**d)
    for i, (_, answer, _) in enumerate(steps(LabRun.objects.get(pk=new["id"]))):
        send(action="choose", id=new["id"], step=i, choice=answer if i else 1 - answer, revision=i)
    retry = send(action="finish", id=new["id"], revision=6)["report"]
    assert retry["score"] == 80 and not retry["passed"]
    assert XPEvent.objects.count() == 5 and sorted(recent_scores(entry)) == [80, 100, 100, 100, 100]
    entry.is_active = False
    entry.save()
    assert not c.get(URL).json()["result"]["reports"]
    assert post_json(c, URL, {"action": "open", "id": pk}).status_code == 404


def test_advanced_then_practice_then_new_families():
    now = timezone.now()
    cutoff = now - timedelta(days=90)

    def evidence(n):
        return SimpleNamespace(
            credit=100,
            observed_at=now + timedelta(seconds=n - 5),
            item=SimpleNamespace(family_id=n, attempt_id=n % 2),
        )

    rows = [evidence(n) for n in reversed(range(11))]
    assert applied(rows, True, [], cutoff) == (6, 6)
    assert applied(rows[1:], True, [now], cutoff) == (7, 7)
    assert applied(rows, True, [now], cutoff) == (8, 8)
    assert applied(rows, True, [cutoff], cutoff) == (6, 6)
    assert applied(rows, True, [now], now + timedelta(days=1)) == (1, 8)
