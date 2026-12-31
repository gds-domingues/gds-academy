from datetime import date, timedelta

import pytest
from django.test import Client, override_settings
from django.utils import timezone

from modules.assessment.attempts.services import save, start
from modules.assessment.grading.services import submit
from modules.catalog.models import Book, Chapter, ChapterObjective, Edition, Enrollment
from modules.content.services import lessons_for_chapter
from modules.imports.models import Collection
from modules.insights.intelligence import intelligence, period_key
from modules.learning.models import Reading
from modules.rewards.models import Evidence

from .conftest import make_user
from .test_attempts import bank
from .test_grading import fill


def test_period_starts():
    d = date(2027, 1, 3)
    assert [period_key(d, k) for k in ["day", "week", "month", "year"]] == [
        "2027-01-03",
        "2026-12-28",
        "2027-01-01",
        "2027-01-01",
    ]


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_counts_and_two_books():
    user, chapter, entry = bank()
    assert intelligence(user)["totals"]["mean"] is None
    data, _ = start(user, chapter.pk)
    attempt = fill(user, data, [100] * 10 + [50] * 10)
    item = attempt.items.first()
    save(
        user,
        attempt.pk,
        item.slot,
        {"revision": 1, "active_seconds": 15, "selected": item.selected, "confidence": 20},
    )
    assert not intelligence(user)["series"]
    submit(user, attempt.pk, "fim")
    Reading.objects.create(
        enrollment=entry, lesson=lessons_for_chapter(chapter).first(), completed=True
    )
    output = intelligence(user, "day")
    totals = output["totals"]
    assert totals["responses"] == totals["families"] == 20
    assert totals["mean"] == 75 and totals["partial"] == totals["ideal"] == 10
    assert totals["failed"] == totals["attempts"] == totals["guesses"] == 1
    assert totals["seconds"] == 15 and totals["timed"] == 1
    assert totals["sources"] == [str(attempt.pk)]
    assert sum(n["sample"] for n in output["nodes"]) == 20
    assert all(n["level"] >= 3 for n in output["nodes"])
    shared = chapter.chapter_objectives.first().objective
    other = Edition.objects.create(
        book=Book.objects.create(title="Outra obra", slug="outra-demo", origin="demo")
    )
    second = Chapter.objects.create(edition=other, position=1, title="Assunto relacionado")
    ChapterObjective.objects.create(chapter=second, objective=shared, position=1)
    Enrollment.objects.create(user=user, edition=other, organization=entry.organization)
    related = intelligence(user, objective=shared.pk)
    assert len(related["nodes"]) == 2
    assert sorted(n["level"] for n in related["nodes"])[0] == 0
    assert not intelligence(user, edition=other.pk)["series"]
    assert not intelligence(make_user("outro_grafo"))["nodes"]
    collection = Collection.objects.create(
        edition=other,
        organization=entry.organization,
        reference="Sintética",
        created_by=user,
        can_process=True,
        can_adapt=True,
        can_display=False,
    )
    assert not intelligence(user, edition=other.pk)["nodes"]
    collection.can_display = True
    collection.save()
    Evidence.objects.update(observed_at=timezone.now() - timedelta(days=91))
    past = intelligence(user, edition=chapter.edition_id)
    assert all(n["highest"] >= 3 and n["level"] == 1 and not n["sample"] for n in past["nodes"])
    client = Client()
    client.force_login(user)
    url = "/api/v1/me/intelligence"
    assert client.get(url, {"period": "unknown"}).status_code == 400
    for locale in ["pt-BR", "en"]:
        assert client.get(url, HTTP_ACCEPT_LANGUAGE=locale).json()["result"]["totals"] == totals
