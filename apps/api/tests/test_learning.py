from io import StringIO

import pytest
from django.core.management import call_command
from django.test import Client, override_settings

from modules.accounts.models import User
from modules.content.models import Lesson
from modules.learning.models import Note, Reading
from modules.rewards.models import XPEvent

from .conftest import post_json, put_json


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_private_study_and_reversible_guest():
    call_command("seed_demo", stdout=StringIO())
    a, b = Client(enforce_csrf_checks=True), Client(enforce_csrf_checks=True)
    root = "/api/v1/"
    assert post_json(a, root + "demo/enter", with_csrf=False).status_code == 403
    for session in (a, b):
        response = post_json(session, root + "demo/enter")
        assert response.status_code == 201
        assert session.get(root + "session").json()["guest"]
    first = Lesson.objects.get(chapter__position=1, position=1)
    locked = Lesson.objects.get(chapter__position=2, position=1)
    assert a.get(root + f"lessons/{locked.pk}").status_code == 403
    path = root + f"lessons/{first.pk}"
    lesson = a.get(path).json()
    image = root + "illustrations/" + lesson["images"][0]["id"]
    assert a.get(image).content.startswith(b"<svg ")
    assert Client().get(image).status_code == 401
    url = root + f"progress/{first.pk}"
    data = {"position": 2, "completed": False, "revision": 0}
    assert put_json(a, url, data).status_code == 200
    assert put_json(a, url, data).status_code == 409
    assert a.get(path).json()["reading"]["position"] == 2
    assert b.get(path).json()["reading"]["position"] == 1
    study = a.get(root + f"chapters/{first.chapter_id}/study").json()
    assert study["resume"] == str(first.pk)
    for i in (1, 2):
        assert (
            put_json(a, url, dict(data, revision=i, completed=True, position=3)).status_code == 200
        )
    assert XPEvent.objects.get().delta == 25
    note = {"lesson": str(first.pk), "position": 2, "text": "<strong>texto inerte</strong>"}
    assert post_json(a, root + "notes", note).status_code == 201
    notes = root + "notes?lesson=" + str(first.pk)
    assert a.get(notes).json()["results"][0]["text"] == note["text"]
    assert b.get(notes).json()["count"] == 0
    assert post_json(a, root + "demo/reset").status_code == 204
    assert a.get(root + "me").status_code == 401
    assert User.objects.count() == 1
    assert b.get(root + "me").status_code == 200
    assert (
        not Note.objects.exists() and not Reading.objects.exists() and not XPEvent.objects.exists()
    )


@pytest.mark.django_db
@override_settings(DEMO_MODE=False)
def test_guest_disabled():
    client = Client(enforce_csrf_checks=True)
    assert not client.get("/api/v1/session").json()["demo"]
    assert post_json(client, "/api/v1/demo/enter").status_code == 404
    assert not User.objects.exists()
