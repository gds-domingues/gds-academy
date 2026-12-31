"""A mesma competência sob duas obras fictícias, em banco descartável."""

import pytest
from django.test import override_settings

from modules.assessment.attempts.services import start
from modules.assessment.grading.services import submit
from modules.catalog.models import Book, Chapter, ChapterObjective, Edition, Enrollment
from modules.content.demo import seed_demo_content
from modules.exams.services import command, dashboard
from modules.insights.intelligence import intelligence
from modules.questions.demo import seed_demo_questions
from modules.rewards.models import XPEvent

from .test_attempts import bank
from .test_grading import fill


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_exam_scores_separate_from_academic_results_across_books():
    user, chapter, first = bank()
    second = Edition.objects.create(
        book=Book.objects.create(title="Oficina sintética", slug="oficina-teste", origin="demo")
    )
    chapters = {}
    for previous in Chapter.objects.filter(edition=first.edition):
        current = Chapter.objects.create(
            edition=second, title=previous.title, position=previous.position
        )
        chapters[current.position] = current
        for link in previous.chapter_objectives.all():
            ChapterObjective.objects.create(
                chapter=current, objective=link.objective, position=link.position
            )
    seed_demo_content(second, chapters)
    seed_demo_questions(second, chapters)
    Enrollment.objects.create(user=user, organization=first.organization, edition=second)
    for c, score in [(chapter, 100), (chapters[1], 20)]:
        data, _ = start(user, c.pk)
        attempt = fill(user, data, [score] * 20)
        submit(user, attempt.pk, "entrega-" + str(score))
    before = XPEvent.objects.count()
    for entry in (first.edition, second):
        sim = command(user, {"action": "start", "edition": entry.pk, "blueprint": "v1"})
        assert len(sim["questions"]) == 15
        command(user, {"action": "finish", "id": sim["id"], "revision": 0})
    progress = dashboard(user)
    assert len(progress["history"]) == 2
    assert all(e["exams"] == 1 and e["preliminary"] for e in progress["editions"])
    assert intelligence(user, edition=first.edition_id)["totals"]["mean"] == 100
    assert intelligence(user, edition=second.pk)["totals"]["mean"] == 20
    assert XPEvent.objects.count() == before
