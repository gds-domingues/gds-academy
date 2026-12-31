"""Verifica a carga do piloto no contêiner da API sem alterar registros."""

import os
from collections import Counter

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
django.setup()

from django.conf import settings
from django.test import override_settings
from modules.catalog.models import Chapter, Origin
from modules.content.demo import demo_asset_bytes
from modules.content.models import Asset
from modules.content.services import lesson_payload, lessons_for_chapter
from modules.questions.matrix import plan_disjoint_exams
from modules.questions.services import selectable_versions


def main():
    if settings.IS_PRODUCTION or not settings.DEMO_MODE:
        raise SystemExit("Use uma instalação local em modo de demonstração.")
    chapters = Chapter.objects.filter(
        edition__book__slug="seguranca-mais-guia-demo",
        edition__book__origin=Origin.DEMO,
    ).order_by("position")
    assert len(chapters) == 2
    assets = Asset.objects.filter(edition=chapters[0].edition, origin=Origin.DEMO)
    assert len(assets) == 2 and all(demo_asset_bytes(asset) for asset in assets)
    for chapter in chapters:
        lessons = [lesson_payload(item) for item in lessons_for_chapter(chapter)]
        assert len(lessons) == 3 and all(len(item["sections"]) == 3 for item in lessons)
        assert sum(len(item["images"]) for item in lessons) == 1
        versions = selectable_versions(chapter=chapter)
        assert len(versions) == 40
        assert not selectable_versions(chapter=chapter, include_demo=False).exists()
        plan = plan_disjoint_exams(chapter)
        families = set()
        for exam in (plan.exam_a, plan.exam_b):
            assert len(exam) == 20
            assert Counter(q.difficulty for q in exam) == dict(
                easy=3, medium=7, hard=6, advanced=3, challenge=1
            )
            for item in exam:
                assert item.family_id not in families
                families.add(item.family_id)
                assert sorted(option.score for option in item.choices.all()) == [
                    0,
                    20,
                    50,
                    75,
                    100,
                ]
        assert families == {item.family_id for item in versions}
        with override_settings(DEMO_MODE=False):
            assert not lessons_for_chapter(chapter, include_demo=True).exists()
            assert not selectable_versions(chapter=chapter, include_demo=True).exists()
        print(
            f"Capítulo {chapter.position} OK | 3 lições | 20 + 20 famílias | isolamento OK"
        )


if __name__ == "__main__":
    main()
