"""Testes de inventário, lições, imagens e carga demo de conteúdo."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any

import pytest
from django.core.management import call_command
from django.test import override_settings

from modules.catalog.models import Chapter, Edition, Origin
from modules.content.demo import (
    DEMO_DATA_PATH,
    DemoContentError,
    demo_asset_bytes,
    load_demo_payload,
    seed_demo_content,
)
from modules.content.models import (
    Asset,
    AssetKind,
    AssetPage,
    AssetStatus,
    Lesson,
    LessonImage,
    LessonSection,
    RightsScope,
)
from modules.content.services import (
    ContentValidationError,
    asset_is_usable,
    lesson_payload,
    lessons_for_chapter,
    link_lesson_image,
)

from .test_catalog import build_book

API_DIR = Path(__file__).resolve().parents[1]
FIXTURES_DIR = next(
    parent / "fixtures" / "demo"
    for parent in API_DIR.parents
    if (parent / "fixtures" / "demo").is_dir()
)
CANONICAL_FILES = {
    "content/demo_seguranca_mais.json": (
        API_DIR / "modules" / "content" / "data" / "demo_seguranca_mais.json"
    ),
    "questions/demo_seguranca_mais_a.jsonl": (
        API_DIR / "modules" / "questions" / "data" / "demo_seguranca_mais_a.jsonl"
    ),
    "questions/demo_seguranca_mais_b.jsonl": (
        API_DIR / "modules" / "questions" / "data" / "demo_seguranca_mais_b.jsonl"
    ),
}


def _make_asset(edition: Edition, external_id: str = "prod-guia", **overrides: Any) -> Asset:
    defaults: dict[str, Any] = {
        "edition": edition,
        "external_id": external_id,
        "title": "Guia de produção fictício",
        "kind": AssetKind.SYNTHETIC,
        "format": "text/markdown",
        "origin": Origin.PRODUCTION,
        "status": AssetStatus.AVAILABLE,
        "rights": RightsScope.ORIGINAL,
        "can_process": True,
        "can_adapt": True,
        "can_display": True,
        "storage_key": f"private/{external_id}.md",
    }
    defaults.update(overrides)
    return Asset.objects.create(**defaults)


def _make_lesson(chapter: Chapter, position: int = 1, slug: str = "licao-prod") -> Lesson:
    return Lesson.objects.create(
        chapter=chapter,
        position=position,
        slug=slug,
        title=f"Lição de produção {position}",
        summary="Lição sintética de produção.",
        estimated_minutes=8,
        origin=Origin.PRODUCTION,
        is_published=True,
    )


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_seed_demo_content_is_idempotent_and_matches_spec() -> None:
    out = io.StringIO()
    call_command("seed_demo", stdout=out)
    text = out.getvalue()
    assert "6 lições" in text
    assert "18 seções" in text
    assert "2 imagens" in text
    assert "80 famílias" in text
    assert "80 publicadas" in text
    assert "400 alternativas" in text

    counts = {
        "assets": Asset.objects.count(),
        "pages": AssetPage.objects.count(),
        "lessons": Lesson.objects.count(),
        "sections": LessonSection.objects.count(),
        "images": LessonImage.objects.count(),
    }
    assert counts == {"assets": 2, "pages": 26, "lessons": 6, "sections": 18, "images": 2}

    call_command("seed_demo", stdout=io.StringIO())
    assert {
        "assets": Asset.objects.count(),
        "pages": AssetPage.objects.count(),
        "lessons": Lesson.objects.count(),
        "sections": LessonSection.objects.count(),
        "images": LessonImage.objects.count(),
    } == counts

    assets = {asset.external_id: asset for asset in Asset.objects.all()}
    assert set(assets) == {"demo-guia-seguranca-mais", "demo-ilustracao-ipe"}
    assert assets["demo-guia-seguranca-mais"].pages.count() == 24
    assert assets["demo-ilustracao-ipe"].pages.count() == 2
    for asset in assets.values():
        assert asset.origin == Origin.DEMO
        assert asset.status == AssetStatus.AVAILABLE
        assert asset.rights == RightsScope.ORIGINAL
        assert asset.can_process and asset.can_adapt and asset.can_display
        assert asset.batch == "demo-lote-01"
        assert len(asset.sha256) == 64
        assert asset.size_bytes > 0
        assert asset.storage_key.startswith("demo/private/")

    assert demo_asset_bytes(assets["demo-guia-seguranca-mais"]).count(b"## Ficha ") == 24
    assert demo_asset_bytes(assets["demo-ilustracao-ipe"]).startswith(b"<svg ")
    with override_settings(DEMO_MODE=False), pytest.raises(DemoContentError):
        demo_asset_bytes(assets["demo-ilustracao-ipe"])

    edition = Edition.objects.get(book__slug="seguranca-mais-guia-demo")
    chapters = {chapter.position: chapter for chapter in Chapter.objects.filter(edition=edition)}
    assert set(chapters) == {1, 2}
    for chapter in chapters.values():
        lessons = list(Lesson.objects.filter(chapter=chapter).order_by("position"))
        assert [lesson.position for lesson in lessons] == [1, 2, 3]
        assert all(lesson.origin == Origin.DEMO and lesson.is_published for lesson in lessons)
        for lesson in lessons:
            sections = list(lesson.sections.order_by("position"))
            assert [section.position for section in sections] == [1, 2, 3]
            assert len({section.anchor for section in sections}) == 3
            assert all(section.title.strip() and section.body.strip() for section in sections)

    first_image = LessonImage.objects.select_related(
        "lesson", "lesson__chapter", "asset", "page", "section"
    ).get(lesson__chapter=chapters[1], lesson__position=1)
    assert first_image.origin == Origin.DEMO
    assert first_image.asset.external_id == "demo-ilustracao-ipe"
    assert first_image.page.physical_index == 3
    assert first_image.section.anchor == "canal-independente"
    assert first_image.page.section == first_image.section.title
    assert first_image.alt_text.strip()
    assert first_image.caption.strip()

    second_image = LessonImage.objects.select_related(
        "lesson", "lesson__chapter", "asset", "page", "section"
    ).get(lesson__chapter=chapters[2], lesson__position=1)
    assert second_image.page.physical_index == 14
    assert second_image.section.anchor == "contencao-proporcional"
    assert second_image.page.section == second_image.section.title

    payload = lesson_payload(first_image.lesson)
    Asset.objects.filter(pk=first_image.asset_id).update(can_display=False)
    assert lesson_payload(first_image.lesson)["images"] == []
    with pytest.raises(DemoContentError):
        demo_asset_bytes(first_image.asset)
    assert payload["slug"] == "confirmar-identidade-canal-cadastrado"
    assert len(payload["sections"]) == 3
    assert payload["images"] == [
        {
            "id": first_image.pk,
            "position": 1,
            "asset_id": first_image.asset_id,
            "page_index": 3,
            "section_anchor": "canal-independente",
            "alt_text": first_image.alt_text,
            "caption": first_image.caption,
        }
    ]


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_lessons_for_chapter_hides_demo_when_mode_turns_off() -> None:
    call_command("seed_demo", stdout=io.StringIO())
    demo_edition = Edition.objects.get(book__slug="seguranca-mais-guia-demo")
    demo_chapter = Chapter.objects.get(edition=demo_edition, position=1)
    assert lessons_for_chapter(demo_chapter).count() == 3
    assert lessons_for_chapter(demo_chapter, include_demo=True).count() == 3

    with override_settings(DEMO_MODE=False):
        assert lessons_for_chapter(demo_chapter).count() == 0
        assert lessons_for_chapter(demo_chapter, include_demo=True).count() == 0

    production = build_book("prod-content", chapter_count=1)
    chapter = production.chapters[0]
    visible = _make_lesson(chapter, position=1, slug="visivel")
    hidden = _make_lesson(chapter, position=2, slug="oculta")
    hidden.is_published = False
    hidden.save(update_fields=["is_published", "updated_at"])
    demo_like = Lesson.objects.create(
        chapter=chapter,
        position=3,
        slug="demo-em-producao",
        title="Lição demo em capítulo de produção",
        origin=Origin.DEMO,
        is_published=True,
    )

    with override_settings(DEMO_MODE=False):
        ids = list(lessons_for_chapter(chapter).values_list("pk", flat=True))
        assert ids == [visible.pk]
        assert demo_like.pk not in ids
        assert lessons_for_chapter(chapter, include_demo=True).count() == 1
        Chapter.objects.filter(pk=chapter.pk).update(is_published=False)
        assert not lessons_for_chapter(chapter).exists()


def test_demo_fixtures_match_canonical_data() -> None:
    readme = FIXTURES_DIR / "README.md"
    assert readme.is_file()
    readme_text = readme.read_text(encoding="utf-8")
    for relative, canonical in CANONICAL_FILES.items():
        fixture = FIXTURES_DIR / relative
        assert fixture.is_file(), relative
        assert fixture.read_bytes() == canonical.read_bytes(), relative
        assert canonical.is_file(), relative
        assert canonical.name in readme_text
    assert (
        DEMO_DATA_PATH.read_bytes()
        == CANONICAL_FILES["content/demo_seguranca_mais.json"].read_bytes()
    )
    payload = load_demo_payload()
    assert payload["batch"] == "demo-lote-01"
    assert len(payload["lessons"]) == 6


@pytest.mark.django_db
def test_link_lesson_image_validates_scope_and_asset() -> None:
    book = build_book("conteudo", chapter_count=2)
    chapter = book.chapters[0]
    other_chapter = book.chapters[1]
    lesson = _make_lesson(chapter, position=1, slug="licao-um")
    other_lesson = _make_lesson(chapter, position=2, slug="licao-dois")
    section = LessonSection.objects.create(
        lesson=lesson, position=1, anchor="ancora-um", title="Seção um", body="Corpo um."
    )
    other_section = LessonSection.objects.create(
        lesson=other_lesson,
        position=1,
        anchor="ancora-dois",
        title="Seção dois",
        body="Corpo dois.",
    )
    asset = _make_asset(book.edition, "prod-guia")
    page = AssetPage.objects.create(
        asset=asset,
        physical_index=1,
        printed_label="1",
        section="Seção um",
        chapter=chapter,
    )
    other_chapter_page = AssetPage.objects.create(
        asset=asset,
        physical_index=2,
        printed_label="2",
        section="Outra seção",
        chapter=other_chapter,
    )

    link = link_lesson_image(
        lesson=lesson,
        asset=asset,
        section=section,
        page=page,
        alt_text="Ilustração fictícia da verificação.",
        caption="Legenda fictícia.",
    )
    assert link.origin == Origin.PRODUCTION
    assert link.section_id == section.pk
    assert link.page_id == page.pk

    with pytest.raises(ContentValidationError) as excinfo:
        link_lesson_image(lesson=lesson, asset=asset, section=other_section, alt_text="Texto")
    assert "section" in excinfo.value.errors

    with pytest.raises(ContentValidationError) as excinfo:
        link_lesson_image(lesson=lesson, asset=asset, page=other_chapter_page, alt_text="Texto")
    assert "page" in excinfo.value.errors

    other_asset = _make_asset(book.edition, "prod-outro")
    other_page = AssetPage.objects.create(
        asset=other_asset, physical_index=1, printed_label="1", section="Seção um", chapter=chapter
    )
    with pytest.raises(ContentValidationError) as excinfo:
        link_lesson_image(lesson=lesson, asset=asset, page=other_page, alt_text="Texto")
    assert "page" in excinfo.value.errors

    foreign_book = build_book("conteudo-externo", chapter_count=1)
    foreign_asset = _make_asset(foreign_book.edition, "prod-externo")
    with pytest.raises(ContentValidationError) as excinfo:
        link_lesson_image(lesson=lesson, asset=foreign_asset, alt_text="Texto")
    assert "asset" in excinfo.value.errors

    demo_asset = _make_asset(book.edition, "demo-origem", origin=Origin.DEMO)
    with pytest.raises(ContentValidationError) as excinfo:
        link_lesson_image(lesson=lesson, asset=demo_asset, alt_text="Texto")
    assert "origin" in excinfo.value.errors

    with pytest.raises(ContentValidationError) as excinfo:
        link_lesson_image(lesson=lesson, asset=asset, alt_text="   ")
    assert "alt_text" in excinfo.value.errors

    restricted = _make_asset(book.edition, "prod-restrito", rights=RightsScope.RESTRICTED)
    with pytest.raises(ContentValidationError) as excinfo:
        link_lesson_image(lesson=lesson, asset=restricted, alt_text="Texto")
    assert "asset" in excinfo.value.errors


@pytest.mark.django_db
def test_asset_is_usable_requires_rights_and_permissions() -> None:
    book = build_book("ativo", chapter_count=1)
    good = _make_asset(book.edition, "prod-bom")
    assert asset_is_usable(good, require_adapt=True)
    assert asset_is_usable(good, require_adapt=False)

    no_adapt = _make_asset(book.edition, "prod-sem-adapt", can_adapt=False)
    assert not asset_is_usable(no_adapt, require_adapt=True)
    assert asset_is_usable(no_adapt, require_adapt=False)

    no_display = _make_asset(book.edition, "prod-sem-exibir", can_display=False)
    assert not asset_is_usable(no_display, require_adapt=False)

    quarantined = _make_asset(book.edition, "prod-quarentena", status=AssetStatus.QUARANTINED)
    assert not asset_is_usable(quarantined)

    restricted = _make_asset(book.edition, "prod-restrito", rights=RightsScope.RESTRICTED)
    assert not asset_is_usable(restricted)

    licensed = _make_asset(book.edition, "prod-licenciado", rights=RightsScope.LICENSED)
    assert asset_is_usable(licensed)


@pytest.mark.django_db
@override_settings(DEMO_MODE=False)
def test_seed_demo_content_requires_demo_mode_and_demo_edition() -> None:
    production = build_book("prod-seed", chapter_count=2)
    chapters = {chapter.position: chapter for chapter in production.chapters}
    with pytest.raises(DemoContentError, match="DEMO_MODE"):
        seed_demo_content(production.edition, chapters)
    assert Asset.objects.count() == 0

    with override_settings(DEMO_MODE=True):
        with pytest.raises(DemoContentError, match="edição de demonstração"):
            seed_demo_content(production.edition, chapters)
        assert Asset.objects.count() == 0

        demo = build_book("demo-seed-content", origin=Origin.DEMO, chapter_count=2)
        only_chapter = {1: demo.chapters[0]}
        with pytest.raises(DemoContentError, match="capítulo inexistente"):
            seed_demo_content(demo.edition, only_chapter)
        assert Asset.objects.count() == 0
        assert AssetPage.objects.count() == 0

        demo_chapters = {chapter.position: chapter for chapter in demo.chapters}
        result = seed_demo_content(demo.edition, demo_chapters)
        assert result.assets == 2
        assert result.lessons == 6


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_seed_preserves_blocked_assets_and_production_records() -> None:
    demo = build_book("conflito-ativo", origin=Origin.DEMO, chapter_count=2)
    chapters = {chapter.position: chapter for chapter in demo.chapters}
    existing = _make_asset(demo.edition, external_id="demo-guia-seguranca-mais")
    with pytest.raises(DemoContentError, match="substituir"):
        seed_demo_content(demo.edition, chapters)
    existing.refresh_from_db()
    assert existing.origin == Origin.PRODUCTION
    existing.delete()
    seed_demo_content(demo.edition, chapters)
    source = Asset.objects.get(external_id="demo-guia-seguranca-mais")
    source.can_adapt = False
    source.save()
    with pytest.raises(DemoContentError, match="reativar"):
        seed_demo_content(demo.edition, chapters)
    source.refresh_from_db()
    assert not source.can_adapt
