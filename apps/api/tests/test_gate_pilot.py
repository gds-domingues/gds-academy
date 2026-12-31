"""A03 — a correção editorial não modifica uma prova que já começou."""

import pytest
from django.test import override_settings

from modules.assessment.attempts.models import AttemptItem
from modules.assessment.attempts.services import start
from modules.assessment.grading.services import submit
from modules.questions.demo import DATA_DIR, DEMO_FILES, load_demo_rows
from modules.questions.models import ReviewOutcome
from modules.questions.services import (
    create_question_version,
    publish_version,
    record_review,
    retire_version,
    selectable_versions,
    submit_for_review,
)

from .test_attempts import bank
from .test_grading import fill


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_corrected_version_preserves_inflight_exam():
    user, chapter, _ = bank()
    original, _ = start(user, chapter.pk)
    item = AttemptItem.objects.get(attempt_id=original["id"], slot=1)
    prior = item.version
    options = next(
        row["options"]
        for row in load_demo_rows(DATA_DIR / DEMO_FILES[1])
        if row["external_id"] == prior.external_id
    )
    for option in options:
        if option["score"] in (0, 100):
            option["score"] = 100 - option["score"]
    revised = create_question_version(
        family=prior.family,
        external_id=prior.external_id,
        version_number=2,
        difficulty=prior.difficulty,
        objective=prior.objective,
        language=prior.language,
        stem="Cenário revisado. " + prior.stem,
        explanation=prior.explanation,
        choices=options,
        source_asset=prior.source_asset,
        source_section=prior.source_section,
        source_page_index=prior.source_page_index,
        source_page_label=prior.source_page_label,
        tags=prior.tags,
        batch=prior.batch,
    )
    submit_for_review(revised)
    record_review(revised, ReviewOutcome.APPROVED, reviewer=None, note="Ensaio A03.")
    retire_version(prior)
    publish_version(revised)
    assert selectable_versions(chapter=chapter).get(family=prior.family) == revised
    assert start(user, chapter.pk) == (original, False)
    item.refresh_from_db()
    assert item.version_id == prior.pk
    fill(user, original, [100] * 20)
    graded = submit(user, original["id"], "gate-v1")
    assert graded["earned"] == 2000
    assert graded["items"][0]["stem"] == prior.stem
