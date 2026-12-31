from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from io import StringIO
from threading import Barrier
from types import SimpleNamespace

import pytest
from django.core.management import call_command
from django.db import connection, connections
from django.test import override_settings

from base.exceptions import APIError
from modules.assessment.attempts.models import Attempt, PoolAlert
from modules.assessment.attempts.services import save, start
from modules.assessment.selection.planner import select
from modules.catalog.models import Chapter
from modules.catalog.services import enroll
from modules.questions.matrix import CHAPTER_BANK_MATRIX, EXAM_MATRIX_QUOTA
from modules.questions.models import QuestionVersion

from .conftest import make_user


def bank():
    call_command("seed_demo", stdout=StringIO())
    chapter = Chapter.objects.get(edition__book__slug="seguranca-mais-guia-demo", position=1)
    user = make_user("teste_tentativa")
    enrollment, _ = enroll(user, chapter.edition_id)
    return user, chapter, enrollment


@pytest.mark.parametrize("size", [19, 20, 39, 40])
def test_overlap_and_matrix(size):
    levels = list(Counter(CHAPTER_BANK_MATRIX).elements())
    pool = [
        SimpleNamespace(family_id=i, objective_id=i % 3, difficulty=d)
        for i, d in enumerate(levels[:size])
    ]
    first, info = select(pool + pool, set(), Counter(), Counter())
    assert info["available"] == size
    if size < 20:
        assert first == []
        return
    old = {v.family_id for v in first}
    second, report = select(pool, old, Counter(old), Counter(v.objective_id for v in first))
    new = {v.family_id for v in second}
    assert len(old) == len(new) == 20
    assert len(new & old) == report["repeated"] == 40 - size
    if size == 40:
        for chosen in (first, second):
            assert Counter(v.difficulty for v in chosen) == EXAM_MATRIX_QUOTA
            assert sorted(Counter(v.objective_id for v in chosen).values()) == [6, 7, 7]


def test_selection_prefers_unseen_and_least_exposed_objectives():
    pool = [SimpleNamespace(family_id=i, objective_id=i, difficulty="easy") for i in range(41)]
    chosen, report = select(pool, set(), Counter({0: 1}), Counter({i: 2 for i in range(21)}))
    assert {v.family_id for v in chosen} == set(range(21, 41))
    assert report["difference"]["easy"] == 17


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_pool_alert_revocation_and_frozen_versions():
    user, chapter, enrollment = bank()
    versions = QuestionVersion.objects.filter(family__chapter=chapter)
    keys = list(versions.values_list("pk", flat=True))
    versions.filter(pk__in=keys[19:]).update(state="retired")
    with pytest.raises(APIError) as exc:
        start(user, chapter.pk)
    assert exc.value.status_code == 422
    assert PoolAlert.objects.get(chapter=chapter).eligible == 19
    assert not Attempt.objects.exists()
    versions.filter(pk=keys[19]).update(state="published")
    data, created = start(user, chapter.pk)
    assert created and data["limited_pool"] and not PoolAlert.objects.exists()
    versions.update(state="retired")
    assert start(user, chapter.pk) == (data, False)
    answer = {"revision": 0, "selected": data["items"][0]["options"][1]["id"]}
    enrollment.is_active = False
    enrollment.save()
    with pytest.raises(APIError) as forbidden:
        save(user, data["id"], 1, answer)
    assert forbidden.value.status_code == 404


@pytest.mark.django_db(transaction=True)
@override_settings(DEMO_MODE=True)
def test_concurrent_start_and_answer():
    if connection.vendor != "postgresql":
        pytest.skip("Requer bloqueio de linhas do PostgreSQL")
    user, chapter, _ = bank()
    barrier = Barrier(2, timeout=12)

    def run(i):
        try:
            barrier.wait()
            data, created = start(user, chapter.pk)
            barrier.wait()
            option = data["items"][0]["options"][i]["id"]
            try:
                save(user, data["id"], 1, {"selected": option, "revision": 0})
                status = 200
            except APIError as error:
                status = error.status_code
            return data, created, status
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        a, b = pool.map(run, [0, 1], timeout=35)
    assert a[0] == b[0] and a[1] != b[1]
    assert sorted([a[2], b[2]]) == [200, 409]
    assert Attempt.objects.get().items.get(slot=1).revision == 1
