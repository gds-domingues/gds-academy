"""Serviços transacionais de criação, revisão, publicação e seleção de questões."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from django.db import IntegrityError, transaction
from django.db.models import Exists, F, OuterRef, Q, QuerySet

from modules.accounts.models import Role, User
from modules.accounts.policies import demo_mode_enabled
from modules.accounts.services import user_has_role
from modules.catalog.models import ChapterObjective, Edition, Objective, Origin
from modules.content.models import Asset, AssetPage, AssetStatus, RightsScope

from .models import (
    Difficulty,
    QuestionChoice,
    QuestionFamily,
    QuestionKind,
    QuestionReview,
    QuestionState,
    QuestionVersion,
    ReviewOutcome,
)
from .validation import (
    QuestionPermissionError,
    QuestionValidationError,
    QuestionWorkflowError,
    find_duplicate_version,
    sanitize_choice_payload,
    validate_version_payload,
)


def _require_demo_system_actor(version: QuestionVersion, action: str) -> None:
    if version.origin != Origin.DEMO or not demo_mode_enabled():
        raise QuestionPermissionError(
            f"{action} exige pessoa autorizada; o sistema só atua em lote demo com DEMO_MODE ativo."
        )


def create_question_version(
    *,
    family: QuestionFamily,
    external_id: str,
    difficulty: str,
    objective: Objective,
    language: str,
    stem: str,
    explanation: str,
    choices: Sequence[Mapping[str, Any]],
    source_asset: Asset,
    source_page_index: int | None = None,
    source_page_label: str = "",
    source_section: str = "",
    tags: Sequence[str] = (),
    kind: str = QuestionKind.DECISION,
    author: User | None = None,
    batch: str = "",
    version_number: int = 1,
) -> QuestionVersion:
    """Cria uma versão em rascunho; toda importação começa neste estado."""

    if family.origin == Origin.DEMO and not demo_mode_enabled():
        raise QuestionPermissionError("Conteúdo de demonstração exige DEMO_MODE ativo.")
    prepared_choices = sanitize_choice_payload(choices)

    edition = Edition.objects.select_related("book").get(pk=family.chapter.edition_id)
    external_clean = external_id.strip()
    if not external_clean:
        raise QuestionValidationError({"external_id": ["Identificador externo obrigatório."]})
    if (
        isinstance(version_number, bool)
        or not isinstance(version_number, int)
        or version_number < 1
    ):
        raise QuestionValidationError({"version": ["Número de versão deve ser inteiro positivo."]})
    if difficulty not in Difficulty.values:
        raise QuestionValidationError({"difficulty": ["Dificuldade inválida."]})
    if QuestionVersion.objects.filter(
        edition=edition, external_id=external_clean, version=version_number
    ).exists():
        raise QuestionValidationError(
            {"external_id": ["Já existe versão com este identificador externo nesta edição."]}
        )

    duplicate = find_duplicate_version(
        edition_id=edition.pk,
        stem=stem,
        option_texts=[choice["text"] for choice in prepared_choices],
    )
    if duplicate is not None and (
        duplicate.family_id != family.pk or version_number <= duplicate.version
    ):
        raise QuestionValidationError(
            {
                "duplicate": [
                    f"Duplicata exata da versão {duplicate.external_id} v{duplicate.version}."
                ]
            }
        )

    try:
        with transaction.atomic():
            version = QuestionVersion.objects.create(
                family=family,
                edition=edition,
                external_id=external_clean,
                version=version_number,
                language=language,
                state=QuestionState.DRAFT,
                kind=kind,
                difficulty=difficulty,
                objective=objective,
                stem=stem.strip(),
                explanation=explanation.strip(),
                source_asset=source_asset,
                source_page_index=source_page_index,
                source_page_label=source_page_label.strip(),
                source_section=source_section.strip(),
                origin=family.origin,
                batch=batch.strip(),
                tags=list(tags),
                author=author,
            )
            for choice in prepared_choices:
                QuestionChoice.objects.create(version=version, **choice)
            validate_version_payload(version)
    except IntegrityError as exc:
        raise QuestionValidationError(
            {"external_id": ["Conflito de unicidade ao criar versão; nada foi gravado."]}
        ) from exc
    return version


@transaction.atomic
def submit_for_review(version: QuestionVersion) -> QuestionVersion:
    version.refresh_from_db(from_queryset=QuestionVersion.objects.select_for_update())
    if version.state != QuestionState.DRAFT:
        raise QuestionWorkflowError("Somente versões em rascunho podem entrar em revisão.")
    validate_version_payload(version)
    version.state = QuestionState.IN_REVIEW
    version.save(update_fields=["state", "updated_at"])
    return version


@transaction.atomic
def record_review(
    version: QuestionVersion,
    outcome: str,
    *,
    reviewer: User | None = None,
    note: str = "",
) -> QuestionReview:
    """Registra parecer; aprovação exige revisor independente e rubrica íntegra."""

    version.refresh_from_db(from_queryset=QuestionVersion.objects.select_for_update())
    if version.state != QuestionState.IN_REVIEW:
        raise QuestionWorkflowError("Parecer só pode ser registrado durante a revisão.")
    if outcome not in ReviewOutcome.values:
        raise QuestionValidationError({"outcome": ["Parecer editorial inválido."]})

    if reviewer is None:
        _require_demo_system_actor(version, "Parecer")
    elif not (user_has_role(reviewer, Role.REVIEWER) or user_has_role(reviewer, Role.ADMIN)):
        raise QuestionPermissionError("Somente revisor ou administrador registra parecer.")
    elif version.author_id == reviewer.pk:
        raise QuestionPermissionError("O autor não pode revisar a própria questão.")

    if outcome == ReviewOutcome.APPROVED:
        validate_version_payload(version)
        new_state = QuestionState.APPROVED
    elif outcome == ReviewOutcome.CHANGES_REQUESTED:
        new_state = QuestionState.DRAFT
    else:
        new_state = QuestionState.RETIRED

    review = QuestionReview.objects.create(
        version=version,
        reviewer=reviewer,
        outcome=outcome,
        note=note.strip(),
    )
    version.state = new_state
    if outcome == ReviewOutcome.APPROVED:
        version.approved_by = reviewer
    version.save(update_fields=["state", "approved_by", "updated_at"])
    return review


@transaction.atomic
def publish_version(version: QuestionVersion, *, publisher: User | None = None) -> QuestionVersion:
    """Libera versão aprovada para seleção; exige editor autorizado ou lote demo."""

    version.refresh_from_db(from_queryset=QuestionVersion.objects.select_for_update())
    if version.state != QuestionState.APPROVED:
        raise QuestionWorkflowError("Somente versões aprovadas podem ser publicadas.")
    if publisher is None:
        _require_demo_system_actor(version, "Publicação")
    elif not user_has_role(publisher, Role.ADMIN):
        raise QuestionPermissionError("Somente editor autorizado pode publicar versões.")
    validate_version_payload(version)
    version.state = QuestionState.PUBLISHED
    version.save(update_fields=["state", "published_at", "updated_at"])
    return version


@transaction.atomic
def retire_version(version: QuestionVersion, *, actor: User | None = None) -> QuestionVersion:
    """Retira versão sem apagar histórico, tentativas ou alternativas."""

    version.refresh_from_db(from_queryset=QuestionVersion.objects.select_for_update())
    if version.state == QuestionState.RETIRED:
        return version
    if actor is None:
        _require_demo_system_actor(version, "Retirada")
    elif not (user_has_role(actor, Role.ADMIN) or user_has_role(actor, Role.REVIEWER)):
        raise QuestionPermissionError("Somente editor ou revisor autorizado pode retirar versões.")
    version.state = QuestionState.RETIRED
    version.save(update_fields=["state", "updated_at"])
    return version


def selectable_versions(
    *,
    edition: Edition | Any | None = None,
    chapter: Any | None = None,
    include_demo: bool | None = None,
) -> QuerySet[QuestionVersion]:
    """Versões publicadas e elegíveis; itens demo ficam fora do catálogo de produção."""

    allow_demo = demo_mode_enabled() and include_demo is not False
    approval = QuestionReview.objects.filter(
        version_id=OuterRef("pk"), outcome=ReviewOutcome.APPROVED
    ).filter(
        Q(reviewer_id=OuterRef("approved_by_id")) | Q(reviewer=None, version__origin=Origin.DEMO)
    )
    objective_link = ChapterObjective.objects.filter(
        chapter_id=OuterRef("family__chapter_id"), objective_id=OuterRef("objective_id")
    )
    page = AssetPage.objects.filter(
        asset_id=OuterRef("source_asset_id"), physical_index=OuterRef("source_page_index")
    ).filter(
        Q(chapter_id=None) | Q(chapter_id=OuterRef("family__chapter_id")),
        Q(section="") | Q(section=OuterRef("source_section")),
    )
    queryset = (
        QuestionVersion.objects.filter(
            state=QuestionState.PUBLISHED,
            published_at__isnull=False,
            source_asset__status=AssetStatus.AVAILABLE,
            source_asset__can_process=True,
            source_asset__can_display=True,
            source_asset__can_adapt=True,
            source_asset__edition_id=F("edition_id"),
            source_asset__origin=F("origin"),
            language=F("edition__language"),
            objective__origin=F("origin"),
            edition__is_published=True,
            edition__book__is_published=True,
            family__chapter__is_published=True,
            edition_id=F("family__chapter__edition_id"),
        )
        .exclude(source_asset__rights=RightsScope.RESTRICTED)
        .filter(Exists(approval), Exists(objective_link))
        .filter(
            Q(editorialitem__isnull=True)
            | Q(
                editorialitem__state="published",
                editorialitem__source__batch__collection__can_process=True,
                editorialitem__source__batch__collection__can_adapt=True,
                editorialitem__source__batch__collection__can_display=True,
            )
        )
        .filter(Q(source_page_index=None) | Exists(page))
        .filter(origin=F("family__origin"))
        .filter(origin=F("edition__book__origin"))
        .select_related("family", "family__chapter", "edition__book", "objective", "source_asset")
        .prefetch_related("choices")
    )
    if edition is not None:
        queryset = queryset.filter(edition=edition)
    if chapter is not None:
        queryset = queryset.filter(family__chapter=chapter)
    if not allow_demo:
        queryset = queryset.filter(
            origin=Origin.PRODUCTION,
            family__origin=Origin.PRODUCTION,
            edition__book__origin=Origin.PRODUCTION,
        )
    return queryset.order_by(
        "family__chapter__position", "difficulty", "family__code", "version", "id"
    )


def production_version_count() -> int:
    """Contagem de versões de produção publicadas; demonstração nunca entra aqui."""

    return selectable_versions(include_demo=False).count()
