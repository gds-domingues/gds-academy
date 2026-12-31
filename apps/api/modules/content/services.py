"""Regras de inventário, visibilidade e vínculos de imagens."""

from __future__ import annotations

from django.db.models import F, Q, QuerySet

from modules.accounts.policies import demo_mode_enabled
from modules.catalog.models import Chapter, Edition, Origin

from .models import Asset, AssetPage, AssetStatus, Lesson, LessonImage, LessonSection, RightsScope


class ContentValidationError(ValueError):
    """Erro de consistência entre ativo, página, lição e seção."""

    def __init__(self, errors: dict[str, list[str]]) -> None:
        self.errors = errors
        summary = "; ".join(message for messages in errors.values() for message in messages)
        super().__init__(summary or "Conteúdo inválido.")


def asset_is_usable(asset: Asset, *, require_adapt: bool = True) -> bool:
    """Ativo disponível, com direitos não restritos e permissões necessárias."""

    if asset.status != AssetStatus.AVAILABLE:
        return False
    if asset.rights == RightsScope.RESTRICTED:
        return False
    if not (asset.can_process and asset.can_display):
        return False
    return bool(asset.can_adapt) if require_adapt else True


def validate_lesson_image_link(link: LessonImage) -> None:
    """Confere coerência de edição, origem, página e seção antes de persistir."""

    errors: dict[str, list[str]] = {}
    lesson = link.lesson
    asset = link.asset
    edition: Edition = lesson.chapter.edition

    if asset.edition_id != edition.pk:
        errors.setdefault("asset", []).append("O ativo deve pertencer à mesma edição da lição.")
    if link.origin != lesson.origin or asset.origin != lesson.origin:
        errors.setdefault("origin", []).append("Lição, imagem e ativo devem ter a mesma origem.")
    if not asset_is_usable(asset, require_adapt=False):
        errors.setdefault("asset", []).append("O ativo não está disponível para exibição.")

    if link.section_id is not None:
        section: LessonSection = link.section
        if section.lesson_id != lesson.pk:
            errors.setdefault("section", []).append("A seção deve pertencer à mesma lição.")

    if link.page_id is not None:
        page: AssetPage = link.page
        if page.asset_id != asset.pk:
            errors.setdefault("page", []).append("A página deve pertencer ao ativo vinculado.")
        if page.chapter_id is not None and page.chapter_id != lesson.chapter_id:
            errors.setdefault("page", []).append("A página pertence a outro capítulo.")

    if not link.alt_text.strip():
        errors.setdefault("alt_text", []).append("O texto alternativo é obrigatório.")

    if errors:
        raise ContentValidationError(errors)


def link_lesson_image(
    *,
    lesson: Lesson,
    asset: Asset,
    alt_text: str,
    section: LessonSection | None = None,
    page: AssetPage | None = None,
    position: int = 1,
    caption: str = "",
) -> LessonImage:
    """Cria ou atualiza o vínculo de imagem por posição, validando página e seção."""

    link = LessonImage(
        lesson=lesson,
        section=section,
        asset=asset,
        page=page,
        position=position,
        alt_text=alt_text,
        caption=caption,
        origin=lesson.origin,
    )
    validate_lesson_image_link(link)
    link.save()
    return link


def lessons_for_chapter(
    chapter: Chapter, *, include_demo: bool | None = None, published_only: bool = True
) -> QuerySet[Lesson]:
    """Lições visíveis do capítulo; demonstração só aparece com DEMO_MODE ativo."""

    allow_demo = demo_mode_enabled() and include_demo is not False
    queryset = Lesson.objects.filter(
        chapter=chapter, origin=F("chapter__edition__book__origin")
    ).select_related("chapter__edition__book")
    if published_only:
        queryset = queryset.filter(
            is_published=True,
            chapter__is_published=True,
            chapter__edition__is_published=True,
            chapter__edition__book__is_published=True,
        ).filter(
            Q(editorial__isnull=True)
            | Q(
                editorial__state="published",
                editorial__source__batch__collection__can_process=True,
                editorial__source__batch__collection__can_display=True,
                editorial__source__batch__collection__can_adapt=True,
                editorial__source__batch__asset__status=AssetStatus.AVAILABLE,
                editorial__source__batch__asset__can_process=True,
                editorial__source__batch__asset__can_adapt=True,
                editorial__source__batch__asset__can_display=True,
            )
        )
    if not allow_demo:
        queryset = queryset.exclude(origin=Origin.DEMO).exclude(
            chapter__edition__book__origin=Origin.DEMO
        )
    return queryset.order_by("position", "id")


def _visible_image(image: LessonImage) -> bool:
    try:
        validate_lesson_image_link(image)
    except ContentValidationError:
        return False
    return True


def lesson_payload(lesson: Lesson) -> dict[str, object]:
    """Estrutura pública mínima de leitura, sem dados privados de correção."""

    if not lessons_for_chapter(lesson.chapter).filter(pk=lesson.pk).exists():
        raise Lesson.DoesNotExist
    return {
        "id": lesson.pk,
        "chapter_id": lesson.chapter_id,
        "position": lesson.position,
        "slug": lesson.slug,
        "title": lesson.title,
        "summary": lesson.summary,
        "estimated_minutes": lesson.estimated_minutes,
        "origin": lesson.origin,
        "sections": [
            {
                "id": section.pk,
                "position": section.position,
                "anchor": section.anchor,
                "title": section.title,
                "body": section.body,
            }
            for section in lesson.sections.order_by("position", "id")
        ],
        "images": [
            {
                "id": image.pk,
                "position": image.position,
                "asset_id": image.asset_id,
                "page_index": image.page.physical_index if image.page else None,
                "section_anchor": image.section.anchor if image.section else None,
                "alt_text": image.alt_text,
                "caption": image.caption,
            }
            for image in lesson.images.select_related("asset", "page", "section").order_by(
                "position", "id"
            )
            if _visible_image(image)
        ],
    }
