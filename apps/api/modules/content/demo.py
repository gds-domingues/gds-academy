"""Carga idempotente do conteúdo sintético de demonstração da cooperativa Ipê."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from django.db import transaction

from modules.accounts.policies import demo_mode_enabled
from modules.catalog.models import Chapter, Edition, Origin

from .models import (
    Asset,
    AssetKind,
    AssetPage,
    AssetStatus,
    Lesson,
    LessonImage,
    LessonSection,
    RightsScope,
)
from .services import asset_is_usable, validate_lesson_image_link

DEMO_DATA_PATH = Path(__file__).resolve().parent / "data" / "demo_seguranca_mais.json"


class DemoContentError(ValueError):
    """Fixtures de conteúdo demo inconsistentes ou fora do modo de demonstração."""


@dataclass(frozen=True)
class ContentSeedResult:
    assets: int
    pages: int
    lessons: int
    sections: int
    images: int


def load_demo_payload(path: Path | None = None) -> dict[str, Any]:
    source = path or DEMO_DATA_PATH
    payload = json.loads(source.read_text(encoding="utf-8"))
    if payload.get("schema_version") != 1:
        raise DemoContentError("Versão de schema do conteúdo demo não suportada.")
    return payload


def demo_asset_bytes(asset: Asset) -> bytes:
    """Resolve apenas o pacote sintético local, sem abrir caminhos fornecidos pelo banco."""
    if not demo_mode_enabled():
        raise DemoContentError("Conteúdo demo exige DEMO_MODE ativo.")
    current = Asset.objects.filter(
        pk=asset.pk, origin=Origin.DEMO, edition__book__origin=Origin.DEMO
    ).first()
    if current is None or not asset_is_usable(current, require_adapt=False):
        raise DemoContentError("Ativo indisponível.")
    for spec in load_demo_payload()["assets"]:
        if (spec["external_id"], spec["storage_key"], spec["format"]) != (
            current.external_id,
            current.storage_key,
            current.format,
        ):
            continue
        data = spec["source_text"].encode("utf-8")
        if len(data) == current.size_bytes and hashlib.sha256(data).hexdigest() == current.sha256:
            return data
    raise DemoContentError("O ativo não corresponde ao pacote de demonstração.")


@transaction.atomic
def seed_demo_content(
    edition: Edition,
    chapters_by_position: dict[int, Chapter],
    *,
    path: Path | None = None,
) -> ContentSeedResult:
    """Cria ou atualiza ativos, páginas, lições, seções e imagens demo.

    Exige ``DEMO_MODE`` ativo e edição com origem ``demo``; nenhum registro de
    produção é alterado ou reutilizado.
    """

    if not demo_mode_enabled():
        raise DemoContentError("Conteúdo demo exige DEMO_MODE ativo.")
    if edition.book.origin != Origin.DEMO:
        raise DemoContentError("Conteúdo demo só pode ser vinculado a edição de demonstração.")

    if any(
        chapter.edition_id != edition.pk or chapter.position != position
        for position, chapter in chapters_by_position.items()
    ):
        raise DemoContentError("Capítulo incompatível com a edição de demonstração.")
    payload = load_demo_payload(path)
    batch = str(payload["batch"])

    assets: dict[str, Asset] = {}
    page_count = 0
    for spec in payload["assets"]:
        if spec.get("origin") != Origin.DEMO:
            raise DemoContentError("Ativo de demonstração precisa ter origem demo.")
        if spec.get("rights") != RightsScope.ORIGINAL:
            raise DemoContentError(
                "Ativo sintético de demonstração precisa ter direitos originais."
            )
        source_text = str(spec["source_text"])
        asset, created = Asset.objects.get_or_create(
            edition=edition,
            external_id=spec["external_id"],
            defaults={
                "title": spec["title"],
                "kind": spec["kind"],
                "format": spec["format"],
                "size_bytes": len(source_text.encode("utf-8")),
                "sha256": hashlib.sha256(source_text.encode("utf-8")).hexdigest(),
                "storage_key": spec["storage_key"],
                "origin": Origin.DEMO,
                "status": AssetStatus.AVAILABLE,
                "rights": RightsScope.ORIGINAL,
                "can_process": True,
                "can_adapt": True,
                "can_display": True,
                "batch": batch,
            },
        )
        if not created and (
            asset.origin != Origin.DEMO
            or asset.batch != batch
            or not asset_is_usable(asset)
            or asset.rights != RightsScope.ORIGINAL
            or asset.storage_key != spec["storage_key"]
            or asset.format != spec["format"]
            or asset.kind != spec["kind"]
            or asset.sha256 != hashlib.sha256(source_text.encode("utf-8")).hexdigest()
        ):
            raise DemoContentError("A carga não pode substituir ou reativar um ativo existente.")
        assets[asset.external_id] = asset
        for page_spec in spec["pages"]:
            chapter = chapters_by_position.get(page_spec["chapter_position"])
            if chapter is None or chapter.edition_id != edition.pk:
                raise DemoContentError("Página demo referencia capítulo inexistente.")
            AssetPage.objects.update_or_create(
                asset=asset,
                physical_index=page_spec["physical_index"],
                defaults={
                    "printed_label": page_spec["printed_label"],
                    "section": page_spec["section"],
                    "chapter": chapter,
                },
            )
            page_count += 1

    lesson_count = 0
    section_count = 0
    image_count = 0
    for lesson_spec in payload["lessons"]:
        chapter = chapters_by_position.get(lesson_spec["chapter_position"])
        if chapter is None or chapter.edition_id != edition.pk:
            raise DemoContentError("Lição demo referencia capítulo inexistente.")
        if (
            Lesson.objects.filter(chapter=chapter, position=lesson_spec["position"])
            .exclude(origin=Origin.DEMO, is_published=True)
            .exists()
        ):
            raise DemoContentError("A carga não pode substituir ou republicar uma lição.")
        lesson, _ = Lesson.objects.update_or_create(
            chapter=chapter,
            position=lesson_spec["position"],
            defaults={
                "slug": lesson_spec["slug"],
                "title": lesson_spec["title"],
                "summary": lesson_spec["summary"],
                "estimated_minutes": lesson_spec["estimated_minutes"],
                "origin": Origin.DEMO,
                "is_published": True,
            },
        )
        lesson_count += 1

        sections: dict[str, LessonSection] = {}
        for section_spec in lesson_spec["sections"]:
            section, _ = LessonSection.objects.update_or_create(
                lesson=lesson,
                position=section_spec["position"],
                defaults={
                    "anchor": section_spec["anchor"],
                    "title": section_spec["title"],
                    "body": section_spec["body"],
                },
            )
            sections[section.anchor] = section
            section_count += 1

        for image_spec in lesson_spec["images"]:
            asset = assets.get(image_spec["asset"])
            if asset is None:
                raise DemoContentError("Imagem demo referencia ativo não carregado.")
            page = AssetPage.objects.filter(
                asset=asset, physical_index=image_spec["page_index"]
            ).first()
            if page is None:
                raise DemoContentError("Imagem demo referencia página inexistente.")
            section = sections.get(image_spec["section_anchor"])
            if section is None:
                raise DemoContentError("A imagem aponta para uma seção inexistente.")
            link = LessonImage.objects.filter(
                lesson=lesson, position=image_spec["position"]
            ).first()
            if link is None:
                link = LessonImage(lesson=lesson, position=image_spec["position"])
            elif link.origin != Origin.DEMO:
                raise DemoContentError("Imagem de outra origem já ocupa a posição.")
            link.section = section
            link.asset = asset
            link.page = page
            link.alt_text = image_spec["alt_text"]
            link.caption = image_spec["caption"]
            link.origin = Origin.DEMO
            validate_lesson_image_link(link)
            link.save()
            image_count += 1

    return ContentSeedResult(
        assets=len(assets),
        pages=page_count,
        lessons=lesson_count,
        sections=section_count,
        images=image_count,
    )


def demo_asset_kinds() -> tuple[str, ...]:
    return tuple(AssetKind.values)
