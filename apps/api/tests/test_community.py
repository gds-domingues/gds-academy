from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

import pytest
from django.db import connection, connections
from django.test import Client, override_settings

from modules.accounts.models import Membership
from modules.catalog.services import enroll
from modules.community.models import Cohort, Player, Report
from modules.community.services import command, season

from .conftest import make_user, post_json
from .test_attempts import bank

URL = "/api/v1/me/community"


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_cooperation_and_moderation():
    first, _, entry = bank()
    second, admin, other = [make_user(s) for s in ["colega", "moderador", "visitante"]]
    for u, role in [(second, "student"), (admin, "admin")]:
        Membership.objects.filter(user=u).update(organization=entry.organization, role=role)
        enroll(u, entry.edition_id)
    clients = {}
    for u in (first, second, admin, other):
        c = Client()
        c.force_login(u)
        clients[u] = c
    d = {"edition": str(entry.edition_id), "season": season(), "room": str(entry.organization_id)}

    def call(u, action, expected=200, **kw):
        response = post_json(clients[u], URL, {**d, "action": action, **kw})
        assert response.status_code == expected, response.content
        return response.json().get("result")

    call(first, "join", 400)
    call(first, "play", 403, stage=0, choice=0)
    call(other, "view", 404)
    cohort = Cohort.objects.create(organization=entry.organization, name="Vento")
    cohort.members.add(Membership.objects.get(user=first))
    call(second, "view", 404, room=str(cohort.pk))
    assert not call(first, "view", room=str(cohort.pk))["active"]
    for u in [first, second]:
        assert not call(u, "join", consent=True)["ranked"]
    call(first, "rank", 400)
    assert len(call(first, "rank", consent=True)["ranking"]) == 1
    assert len(call(second, "rank", consent=True)["ranking"]) == 2
    call(second, "play", 409, stage=1, choice=0)
    call(second, "play", 400, stage=0, choice=2)
    for i, v in enumerate([0, 1, 0]):
        play = call(second, "play", stage=i, choice=v)
        assert call(second, "play", stage=i, choice=v) == play
    assert play["points"] == 30 and play["stage"] == 3
    call(second, "play", 409, stage=0, choice=1)
    state = call(first, "view")
    assert state["progress"] == 3 and state["goal"] == 6
    assert state["ranking"][0]["points"] == 30
    assert not any(
        key in str(state) for key in [second.username, str(second.pk), "answers", "correct"]
    )
    target = state["members"][0]["id"]
    assert len(call(first, "mute", target=target)["ranking"]) == 1
    assert len(call(second, "view")["ranking"]) == 1
    call(first, "unmute", target=target)
    for _ in range(2):
        call(first, "report", target=target, reason="abuse")
    assert Report.objects.count() == 1
    flag = call(admin, "view")["flags"][0]["id"]
    call(first, "suspend", 403, target=flag)
    call(admin, "suspend", target=flag)
    call(second, "join", 403, consent=True)
    assert not call(first, "view")["members"]
    call(admin, "reinstate", target=target)
    assert not call(second, "join", consent=True)["ranked"]
    assert call(second, "view")["points"] == 30
    assert not call(first, "unrank")["ranking"]
    call(second, "leave")
    assert not call(first, "view")["members"]
    with patch("modules.community.services.season", return_value="2050-01"):
        call(first, "view", 409)
        assert not call(first, "view", season="2050-01")["active"]


@pytest.mark.django_db(transaction=True)
@override_settings(DEMO_MODE=True)
def test_two_tabs():
    if connection.vendor != "postgresql":
        pytest.skip("PostgreSQL")
    user, _, entry = bank()
    d = {"edition": entry.edition_id, "season": season(), "room": entry.organization_id}
    command(user, {**d, "action": "join", "consent": True})
    barrier = Barrier(2)

    def play(_):
        try:
            barrier.wait(timeout=10)
            return command(user, {**d, "action": "play", "stage": 0, "choice": 0})["points"]
        finally:
            connections.close_all()

    with ThreadPoolExecutor(2) as pool:
        assert list(pool.map(play, range(2))) == [10, 10]
    assert Player.objects.get().answers == [0]
