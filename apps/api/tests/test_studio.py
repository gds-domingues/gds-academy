import base64

import pytest
from django.test import Client

from modules.catalog.models import Book, Chapter, ChapterObjective, Edition, Objective
from modules.catalog.services import enroll
from modules.content.models import EditorialItem
from modules.content.services import lessons_for_chapter
from modules.imports.models import Collection
from modules.imports.services import ingest, register
from modules.questions.demo import DATA_DIR, DEMO_FILES, load_demo_rows
from modules.questions.services import selectable_versions

from .conftest import make_user, post_json

URL = "/api/v1/studio"


@pytest.fixture
def studio(db, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    actors = {}
    clients = {}
    org = None
    for role in ("author", "admin", "reviewer", "student", "other"):
        actor = make_user("teste_" + role)
        member = actor.memberships.get()
        if org is None:
            org = member.organization
        if role != "other":
            member.organization = org
        member.role = role if role != "other" else "reviewer"
        member.save()
        actors[role] = actor
        client = Client(enforce_csrf_checks=True)
        client.force_login(actor)
        clients[role] = client
    book = Book.objects.create(title="Amostra", slug="amostra")
    ed = Edition.objects.create(book=book)
    chapter = Chapter.objects.create(edition=ed, position=1, title="Ensaio")
    goal = Objective.objects.create(code="EX1", title="Objetivo de teste")
    link = ChapterObjective.objects.create(chapter=chapter, objective=goal)
    col = Collection.objects.create(
        organization=org,
        edition=ed,
        created_by=actors["admin"],
        can_process=True,
        can_adapt=True,
        can_display=True,
        reference="Teste de integração",
    )
    batch, _ = register(actors["author"], col.id, "nota.md", b"# Contexto\nMaterial de exemplo")
    assert ingest(batch.id) == "ready"

    def call(role, action, expected=200, **data):
        result = post_json(
            clients[role], URL, {"collection": str(col.id), "action": action, "payload": data}
        )
        assert result.status_code == expected, (role, action, result.json())
        return result.json().get("result")

    assert clients["student"].get(URL).status_code == 403
    assert clients["reviewer"].get(URL).json()["result"]["role"] == "reviewer"
    assert post_json(clients["admin"], URL, {}, with_csrf=False).status_code == 403
    call("student", "panel", 403)
    call("other", "panel", 404)
    call("admin", "release", id=str(batch.pk), confirmed=True)
    base = dict(source=str(batch.records.get().pk), map=str(link.pk), checked=True)
    return actors, clients, col, call, base, chapter


def test_blind_arbitration_and_withdrawal(studio):
    _, _, col, call, base, chapter = studio
    row = load_demo_rows(DATA_DIR / DEMO_FILES[1])[0]
    data = {
        **base,
        "kind": "question",
        **{k: row[k] for k in ("stem", "options", "difficulty", "explanation")},
    }
    item = call("author", "submit", **data)
    pk = item["id"]
    call("author", "submit", 400, **data)
    call("author", "rank", 403, id=pk)
    blind = call("reviewer", "item", id=pk)
    assert not {"ranking", "content", "history"}.intersection(blind)
    assert set(blind["blind"]) == {"kind", "stem", "options"}
    assert call("reviewer", "panel")["sources"] == []
    call("reviewer", "record", 403, id=base["source"])
    call("admin", "publish", 409, id=pk, confirmed=True)
    scores = [o["score"] for o in item["content"]["options"]]
    call("reviewer", "rank", 409, id=pk, ranking=[0] * 5)
    compared = call("reviewer", "rank", id=pk, ranking=scores[::-1])
    assert compared["state"] == "disputed" and compared["content"] == item["content"]
    call("reviewer", "approve", 409, id=pk, note="Sem acordo")
    call("reviewer", "arbitrate", 409, id=pk, note="Sem acordo")
    call("admin", "arbitrate", id=pk, note="Mantida a proposta após conferir o manual.")
    call("admin", "publish", 409, id=pk)
    call("admin", "publish", id=pk, confirmed=True)
    assert selectable_versions(chapter=chapter).count() == 1
    assert call("author", "student", id=pk) == blind["blind"]
    assert call("admin", "panel")["coverage"][0]["published"] == 1
    col.can_display = False
    col.save()
    assert not selectable_versions(chapter=chapter).exists()
    col.can_display = True
    col.save()
    call("admin", "withdraw", id=pk, note="Correção")
    assert not selectable_versions(chapter=chapter).exists()
    assert EditorialItem.objects.get().decisions.count() == 5
    new = call("author", "submit", previous=pk, **data)
    assert new["revision"] == 2
    call("reviewer", "rank", id=new["id"], ranking=[o["score"] for o in new["content"]["options"]])
    call("reviewer", "reject", id=new["id"], note="Reformular o contexto.")
    assert not selectable_versions(chapter=chapter).exists()


def test_lesson_replacement_and_permissions(studio):
    actors, clients, col, call, base, chapter = studio
    params = dict(**base, kind="lesson", title="Aula de teste", body="Primeira seção")
    prior = None
    for version in range(1, 3):
        draft = call("author", "submit", **params, previous=prior)
        pk = draft["id"]
        assert draft["revision"] == version
        call("reviewer", "rank", id=pk)
        call("reviewer", "approve", id=pk, note="Referência conferida.")
        col.can_adapt = False
        col.save()
        call("admin", "publish", 409, id=pk, confirmed=True)
        col.can_adapt = True
        col.save()
        call("admin", "publish", id=pk, confirmed=True)
        assert lessons_for_chapter(chapter).count() == 1
        prior = pk
        params["body"] = "Correção publicada"
    enroll(actors["student"], col.edition_id)
    lesson = lessons_for_chapter(chapter).get()
    path = "/api/v1/lessons/" + str(lesson.pk)
    assert clients["student"].get(path).json()["sections"][0]["body"] == "Correção publicada"
    assert clients["other"].get(path).status_code == 403
    assert (
        post_json(
            clients["other"], "/api/v1/enrollments", {"edition": str(col.edition_id)}
        ).status_code
        == 404
    )
    col.can_display = False
    col.save()
    assert clients["student"].get(path).status_code == 404


def test_legacy_headings_match_preview_and_publication(studio):
    _, _, _, call, base, chapter = studio
    from modules.imports.models import Record

    source = Record.objects.get(pk=base["source"])
    source.payload.update(
        first_line=1,
        body="---\nprivado: teste\n---\n## Exemplo\nLeia [[arquivo|a nota]].",
    )
    source.save()
    data = dict(**base, kind="lesson", title="Aula", body="Exemplo\nLeia a nota.")
    pk = call("author", "submit", **data)["id"]
    expected = "## Exemplo\nLeia a nota."
    assert call("author", "student", id=pk)["body"] == expected
    assert call("reviewer", "item", id=pk)["blind"]["body"] == expected
    call("reviewer", "rank", id=pk)
    call("reviewer", "approve", id=pk, note="Conferido")
    call("admin", "publish", id=pk, confirmed=True)
    assert lessons_for_chapter(chapter).get().sections.get().body == expected
    data["body"] = "Exemplo\nTexto alterado."
    new = call("author", "submit", **data)
    assert new["blind"]["body"] == data["body"]


def test_import_preview_and_self_review(studio):
    _, _, col, call, base, _ = studio
    content = dict(path="rascunho.md", file=base64.b64encode(b"# Nota\nEntrada inerte.").decode())
    assert call("author", "simulate", **content)["counts"] == {"section": 1}
    assert col.batches.count() == 1
    call("author", "import", 409, **content)
    pk = call("admin", "submit", **base, kind="lesson", title="Aula", body="Texto")["id"]
    call("admin", "rank", 409, id=pk)
    call("reviewer", "rank", id=pk)
    call("reviewer", "approve", id=pk, note="Aceito")
    call("admin", "publish", 409, id=pk, confirmed=True)


@pytest.mark.django_db
def test_workshop_is_opt_in_and_isolated(settings):
    from io import StringIO

    from django.core.management import call_command
    from django.core.management.base import CommandError

    from modules.accounts.models import User

    settings.DEMO_MODE = False
    with pytest.raises(CommandError):
        call_command("seed_studio", stdout=StringIO())
    settings.DEMO_MODE = True
    out = StringIO()
    call_command("seed_studio", stdout=out)
    assert len(out.getvalue().splitlines()) == 4
    collection = Collection.objects.get()
    assert collection.organization.memberships.count() == 4
    assert collection.organization.is_demo
    assert collection.edition.book.origin == "demo"
    with pytest.raises(CommandError):
        call_command("seed_studio", stdout=StringIO())
    assert User.objects.count() == 4
