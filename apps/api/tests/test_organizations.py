from uuid import uuid4

import pytest
from django.core.exceptions import PermissionDenied
from django.test import Client, override_settings

from modules.accounts.services import primary_membership
from modules.catalog.services import enroll
from modules.community.services import season
from modules.content.models import Lesson
from modules.imports import services
from modules.imports.models import Collection
from modules.organizations.models import Invite
from modules.progress.models import CourseCompletion

from .conftest import make_user, post_json
from .test_attempts import bank

URL = "/api/v1/me/organizations"


def client(user):
    c = Client()
    c.force_login(user)
    return c


def home(c):
    return c.get(URL).json()["result"]


def send(c, action, expected=200, **kw):
    res = post_json(c, URL, {"current": home(c)["current"], "action": action, **kw})
    assert res.status_code == expected, res.content
    return res.json().get("result")


def promote(user):
    m = primary_membership(user)
    m.role = "admin"
    m.save()
    return client(user)


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_institutions():
    owner, _, entry = bank()
    a = promote(owner)
    b = promote(make_user("outro_gestor"))
    me = home(a)["current"]
    send(a, "group", name="Azul")
    g = home(a)["groups"][0]["id"]
    send(b, "invite", 404, group=g)
    send(a, "assign", group=g, edition=str(entry.edition_id), due="2030-05-01")
    plan = home(a)["plans"][0]["id"]
    send(b, "withdraw", 404, target=plan)
    assert home(b)["plans"] == []
    token = send(a, "invite", group=g)["token"]
    assert token != Invite.objects.get().digest and token not in str(home(a))
    send(a, "cancel", target=home(a)["invites"][0]["id"])
    send(b, "accept", 404, token=token)
    for i in range(5):
        u = make_user(f"participante_{i}")
        c = client(u)
        personal = home(c)["current"]
        send(c, "create", 403, name="Outra")
        send(c, "switch", 404, target=me)
        send(c, "enroll", 404, target=plan)
        token = send(a, "invite", group=g)["token"]
        send(c, "accept", token=token)
        send(b, "accept", 404, token=token)
        send(c, "group", 403, name="X")
        assert "members" not in home(c) and home(c)["plans"][0]["summary"] is None
        send(c, "enroll", target=plan)
        en, _ = enroll(u, entry.edition_id)
        if i == 0:
            CourseCompletion.objects.create(enrollment=en)
        if i < 4:
            assert home(a)["plans"][0]["summary"] == {"hidden": True}
    assert home(a)["plans"][0]["summary"] == {
        "hidden": False,
        "total": 5,
        "completed": 1,
        "percent": 20.0,
    }
    institutional = home(c)["current"]
    send(c, "switch", target=personal)
    assert not home(c)["plans"]
    send(c, "switch", target=institutional)
    send(a, "remove", target=institutional, group=g)
    assert home(c)["current"] == personal and not home(c)["plans"]
    assert home(a)["plans"][0]["summary"] == {"hidden": True}
    send(a, "create", name="Instituição nova")
    assert home(a)["admin"] and not home(a)["groups"]
    send(a, "group", 409, current=me, name="Aba antiga")
    send(a, "switch", target=me)
    send(a, "withdraw", target=plan)
    assert home(a)["plans"] == []


@pytest.mark.django_db
def test_organization_boundary_even_with_existing_enrollment_and_warm_cache(tmp_path, settings):
    settings.DEMO_MODE = True
    settings.MEDIA_ROOT = tmp_path
    owner, chapter, entry = bank()
    other = make_user("gestor_externo")
    a, b = promote(owner), promote(other)
    enroll(other, entry.edition_id)
    lesson = Lesson.objects.get(chapter=chapter, position=1)
    path = f"/api/v1/lessons/{lesson.pk}"
    image = "/api/v1/illustrations/" + a.get(path).json()["images"][0]["id"]
    assert a.get(image).status_code == 200
    ask = {
        "action": "ask",
        "edition": str(entry.edition_id),
        "mode": "search",
        "profile": "teacher",
        "query": "identidade",
        "request_id": str(uuid4()),
        "consent": True,
    }
    assert post_json(a, "/api/v1/me/tutor", ask).json()["result"]["sources"]
    assert post_json(b, "/api/v1/me/tutor", ask).json()["result"]["sources"]
    col = Collection.objects.create(
        organization=entry.organization,
        edition=entry.edition,
        created_by=owner,
        can_process=True,
        can_adapt=True,
        can_display=True,
        reference="Teste interno",
    )
    join = {
        "action": "join",
        "edition": ask["edition"],
        "season": season(),
        "room": str(entry.organization_id),
        "consent": True,
    }
    assert post_json(a, "/api/v1/me/community", join).status_code == 200
    batch, _ = services.register(owner, col.pk, "teste.md", b"# Teste")
    with pytest.raises(PermissionDenied):
        list(services.simulate(other, col.pk, "teste.md", b"# Teste"))
    original = home(a)["current"]
    send(a, "create", name="Outra")
    with pytest.raises(PermissionDenied):
        services.checked(batch.pk)
    for outsider in (a, b):
        for url in [image, path]:
            assert outsider.get(url).status_code in (403, 404)
        assert post_json(outsider, "/api/v1/me/tutor", ask).status_code == 404
        assert not outsider.get("/api/v1/me/tutor").json()["result"]["saved"]
        assert post_json(outsider, "/api/v1/me/community", join).status_code == 404
        assert ask["edition"] not in {e["id"] for e in home(outsider)["editions"]}
        assert not outsider.get("/api/v1/me/labs").json()["result"]["editions"]
    send(a, "switch", target=original)
    assert services.checked(batch.pk) == batch and a.get(image).status_code == 200
