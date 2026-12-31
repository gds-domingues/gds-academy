"""Testes do banco de questões, rubricas, fluxo editorial e matriz de provas."""

from __future__ import annotations

import copy
import io
import json
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from threading import Barrier
from typing import Any

import pytest
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import connection, connections
from django.test import override_settings
from django.utils import timezone

from modules.accounts.models import Role, User
from modules.accounts.services import ensure_user_scope
from modules.catalog.models import Chapter, Edition, Objective, Origin
from modules.content.models import Asset, AssetKind, AssetPage, AssetStatus, RightsScope
from modules.questions.demo import (
    DATA_DIR,
    DEMO_FILES,
    DemoQuestionError,
    load_demo_rows,
    seed_demo_questions,
)
from modules.questions.matrix import (
    CHAPTER_BANK_MATRIX,
    DIFFICULTY_ORDER,
    EXAM_MATRIX_QUOTA,
    InsufficientQuestionPool,
    count_by_difficulty,
    plan_disjoint_exams,
)
from modules.questions.models import (
    Difficulty,
    QuestionChoice,
    QuestionFamily,
    QuestionReview,
    QuestionState,
    QuestionVersion,
    ReviewOutcome,
)
from modules.questions.services import (
    create_question_version,
    production_version_count,
    publish_version,
    record_review,
    retire_version,
    selectable_versions,
    submit_for_review,
)
from modules.questions.validation import (
    QuestionPermissionError,
    QuestionValidationError,
    QuestionWorkflowError,
    content_fingerprint,
    normalize_text,
    sanitize_choice_payload,
    validate_version_payload,
)

from .conftest import make_user
from .test_catalog import BookFixture, build_book


@dataclass
class ProductionContext:
    book: BookFixture
    chapter: Chapter
    asset: Asset
    page: AssetPage
    other_chapter_page: AssetPage
    family: QuestionFamily
    objective: Objective


def _choices(suffix: str = "") -> list[dict[str, Any]]:
    rows = [
        ("a", "Aprovar de imediato sem verificar", 0, "Ignora a verificação independente."),
        ("b", "Encaminhar sem registro", 20, "Não deixa evidência da decisão."),
        (
            "c",
            "Pedir confirmação apenas por e-mail novo",
            50,
            "Usa o canal trazido na solicitação.",
        ),
        (
            "d",
            "Confirmar por canal cadastrado antes de agir",
            100,
            "Valida a identidade pelo canal já registrado.",
        ),
        (
            "e",
            "Suspender tudo até a diretoria responder",
            75,
            "Contém em excesso e atrasa o fluxo.",
        ),
    ]
    return [
        {"id": token, "text": f"{text}{suffix}", "score": score, "rationale": rationale}
        for token, text, score, rationale in rows
    ]


def _production_context(prefix: str) -> ProductionContext:
    book = build_book(prefix, chapter_count=2)
    chapter = book.chapters[0]
    asset = Asset.objects.create(
        edition=book.edition,
        external_id=f"{prefix}-guia",
        title="Guia de produção fictício",
        kind=AssetKind.SYNTHETIC,
        format="text/markdown",
        origin=Origin.PRODUCTION,
        status=AssetStatus.AVAILABLE,
        rights=RightsScope.ORIGINAL,
        can_process=True,
        can_adapt=True,
        can_display=True,
        storage_key=f"private/{prefix}.md",
    )
    page = AssetPage.objects.create(
        asset=asset,
        physical_index=1,
        printed_label="1",
        section="Seção de origem",
        chapter=chapter,
    )
    other_chapter_page = AssetPage.objects.create(
        asset=asset,
        physical_index=2,
        printed_label="2",
        section="Outra seção",
        chapter=book.chapters[1],
    )
    family = QuestionFamily.objects.create(
        chapter=chapter, code=f"{prefix}-fam-01", origin=Origin.PRODUCTION
    )
    return ProductionContext(
        book=book,
        chapter=chapter,
        asset=asset,
        page=page,
        other_chapter_page=other_chapter_page,
        family=family,
        objective=book.objectives[0],
    )


def _create_version(
    ctx: ProductionContext,
    *,
    family: QuestionFamily | None = None,
    external_id: str = "prod-Q-01",
    version_number: int = 1,
    difficulty: str = Difficulty.MEDIUM,
    objective: Objective | None = None,
    language: str | None = None,
    stem: str = "Política de acesso exige confirmação por canal independente.",
    explanation: str = "A verificação independente confirma a identidade antes da mudança.",
    choices: list[dict[str, Any]] | None = None,
    source_asset: Asset | None = None,
    source_page_index: int | None = 1,
    source_page_label: str = "1",
    source_section: str = "Seção de origem",
    tags: tuple[str, ...] = ("acesso",),
    author: User | None = None,
) -> QuestionVersion:
    return create_question_version(
        family=family or ctx.family,
        external_id=external_id,
        version_number=version_number,
        difficulty=difficulty,
        objective=objective or ctx.objective,
        language=language if language is not None else ctx.book.edition.language,
        stem=stem,
        explanation=explanation,
        choices=choices if choices is not None else _choices(),
        source_asset=source_asset or ctx.asset,
        source_page_index=source_page_index,
        source_page_label=source_page_label,
        source_section=source_section,
        tags=tags,
        author=author,
    )


def _user_with_role(username: str, role: str) -> User:
    user = make_user(username)
    ensure_user_scope(user)
    user.memberships.update(role=role)
    return user


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_seed_demo_questions_matrix_uniqueness_and_rubric() -> None:
    out = io.StringIO()
    call_command("seed_demo", stdout=out)
    assert "80 famílias" in out.getvalue()
    assert "80 publicadas" in out.getvalue()
    assert "400 alternativas" in out.getvalue()

    assert QuestionFamily.objects.filter(origin=Origin.DEMO).count() == 80
    assert QuestionVersion.objects.count() == 80
    assert QuestionChoice.objects.count() == 400
    assert QuestionReview.objects.count() == 80
    assert set(QuestionReview.objects.values_list("outcome", flat=True)) == {ReviewOutcome.APPROVED}
    assert all("sintético" in review.note for review in QuestionReview.objects.all())

    versions = list(
        QuestionVersion.objects.select_related(
            "family", "family__chapter", "edition", "objective", "source_asset"
        ).prefetch_related("choices")
    )
    assert {version.state for version in versions} == {QuestionState.PUBLISHED}
    assert all(version.origin == Origin.DEMO for version in versions)
    assert all(version.batch == "demo-lote-01" for version in versions)
    assert all(version.version == 1 for version in versions)
    assert all(version.published_at is not None for version in versions)
    assert all(version.approved_by_id is None and version.author_id is None for version in versions)
    assert len({version.external_id for version in versions}) == 80
    assert len({normalize_text(version.stem) for version in versions}) == 80
    fingerprints = {
        content_fingerprint(version.stem, [choice.text for choice in version.choices.all()])
        for version in versions
    }
    assert len(fingerprints) == 80

    edition = Edition.objects.get(book__slug="seguranca-mais-guia-demo")
    chapters = {chapter.position: chapter for chapter in Chapter.objects.filter(edition=edition)}
    assert set(chapters) == {1, 2}

    for position, prefix in ((1, "A"), (2, "B")):
        chapter = chapters[position]
        chapter_versions = [
            version for version in versions if version.family.chapter_id == chapter.pk
        ]
        assert len(chapter_versions) == 40
        assert len({version.family_id for version in chapter_versions}) == 40
        assert count_by_difficulty(chapter_versions) == dict(CHAPTER_BANK_MATRIX)
        objective_counts = Counter(version.objective.code for version in chapter_versions)
        assert dict(objective_counts) == {
            f"DEMO-{prefix}1": 14,
            f"DEMO-{prefix}2": 13,
            f"DEMO-{prefix}3": 13,
        }
        for version in chapter_versions:
            assert version.edition_id == edition.pk
            assert version.language == "pt-BR"
            assert version.objective.origin == Origin.DEMO
            assert version.explanation.strip()
            assert isinstance(version.tags, list)
            assert version.tags
            assert version.source_asset.origin == Origin.DEMO
            page = version.source_asset.pages.get(physical_index=version.source_page_index)
            assert page.chapter_id == chapter.pk
            assert page.section == version.source_section
            assert page.printed_label == version.source_page_label
            choices = list(version.choices.all())
            assert len(choices) == 5
            assert {choice.score for choice in choices} == {0, 20, 50, 75, 100}
            assert sorted(choice.position for choice in choices) == [1, 2, 3, 4, 5]
            assert len({choice.opaque_id for choice in choices}) == 5
            assert all(
                choice.text.strip() and len(choice.rationale.strip()) >= 8 for choice in choices
            )
            validate_version_payload(version)

    call_command("seed_demo", stdout=io.StringIO())
    assert QuestionFamily.objects.count() == 80
    assert QuestionVersion.objects.count() == 80
    assert QuestionChoice.objects.count() == 400
    assert QuestionReview.objects.count() == 80


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_two_disjoint_exam_plans_follow_matrix_and_are_deterministic() -> None:
    call_command("seed_demo", stdout=io.StringIO())
    edition = Edition.objects.get(book__slug="seguranca-mais-guia-demo")
    chapters = {chapter.position: chapter for chapter in Chapter.objects.filter(edition=edition)}
    selected_families: set[Any] = set()

    for position, prefix in ((1, "A"), (2, "B")):
        chapter = chapters[position]
        plan = plan_disjoint_exams(chapter, include_demo=True)
        again = plan_disjoint_exams(chapter, include_demo=True)
        assert plan.chapter_id == chapter.pk
        assert [version.pk for version in plan.exam_a] == [version.pk for version in again.exam_a]
        assert [version.pk for version in plan.exam_b] == [version.pk for version in again.exam_b]
        assert plan.quota == dict(EXAM_MATRIX_QUOTA)
        assert len(plan.exam_a) == 20
        assert len(plan.exam_b) == 20
        assert count_by_difficulty(plan.exam_a) == dict(EXAM_MATRIX_QUOTA)
        assert count_by_difficulty(plan.exam_b) == dict(EXAM_MATRIX_QUOTA)
        expected_objectives = {
            f"DEMO-{prefix}1",
            f"DEMO-{prefix}2",
            f"DEMO-{prefix}3",
        }
        for exam in (plan.exam_a, plan.exam_b):
            assert all(version.state == QuestionState.PUBLISHED for version in exam)
            assert all(version.origin == Origin.DEMO for version in exam)
            families = [version.family_id for version in exam]
            assert len(set(families)) == 20
            assert {version.objective.code for version in exam} == expected_objectives
            order = [DIFFICULTY_ORDER.index(version.difficulty) for version in exam]
            assert order == sorted(order)
        assert not (set(plan.family_ids_a) & set(plan.family_ids_b))
        chapter_families = set(plan.family_ids_a) | set(plan.family_ids_b)
        assert len(chapter_families) == 40
        selected_families |= chapter_families

    assert len(selected_families) == 80

    with pytest.raises(InsufficientQuestionPool) as excinfo:
        plan_disjoint_exams(chapters[1], include_demo=False)
    assert excinfo.value.chapter_id == chapters[1].pk
    assert excinfo.value.deficits == {
        difficulty: quota * 2 for difficulty, quota in EXAM_MATRIX_QUOTA.items()
    }


@pytest.mark.django_db
@override_settings(DEMO_MODE=True)
def test_demo_bank_is_excluded_from_production_catalog() -> None:
    call_command("seed_demo", stdout=io.StringIO())
    chapter = Chapter.objects.get(edition__book__slug="seguranca-mais-guia-demo", position=1)
    assert production_version_count() == 0
    assert selectable_versions(include_demo=False).count() == 0
    assert selectable_versions(include_demo=True).count() == 80
    assert selectable_versions(include_demo=True, chapter=chapter).count() == 40

    demo_version = QuestionVersion.objects.select_related(
        "family", "objective", "source_asset"
    ).get(external_id="demo-A-01")
    choices_payload = [
        {
            "id": choice.opaque_id,
            "text": choice.text,
            "score": choice.score,
            "rationale": choice.rationale,
        }
        for choice in demo_version.choices.all()
    ]
    with override_settings(DEMO_MODE=False):
        assert production_version_count() == 0
        assert selectable_versions().count() == 0
        assert selectable_versions(include_demo=True).count() == 0
        with pytest.raises(QuestionPermissionError):
            create_question_version(
                family=demo_version.family,
                external_id="demo-A-01-v2",
                version_number=2,
                difficulty=Difficulty.EASY,
                objective=demo_version.objective,
                language="pt-BR",
                stem="Nova versão demo bloqueada fora do modo de demonstração.",
                explanation="Explicação privada da variante.",
                choices=choices_payload,
                source_asset=demo_version.source_asset,
                source_page_index=demo_version.source_page_index,
                source_page_label=demo_version.source_page_label,
                source_section=demo_version.source_section,
                tags=["demo"],
            )
    assert QuestionVersion.objects.filter(external_id="demo-A-01-v2").count() == 0


@pytest.mark.django_db
@override_settings(DEMO_MODE=False)
def test_editorial_workflow_enforces_roles_and_preserves_history() -> None:
    ctx = _production_context("fluxo")
    author = _user_with_role("autor_fluxo", Role.AUTHOR)
    student = _user_with_role("aluno_fluxo", Role.STUDENT)
    reviewer = _user_with_role("revisor_fluxo", Role.REVIEWER)
    admin = _user_with_role("admin_fluxo", Role.ADMIN)

    version = _create_version(ctx, author=author)
    assert version.state == QuestionState.DRAFT
    assert version.author_id == author.pk
    assert list(version.choices.order_by("position").values_list("opaque_id", flat=True)) == [
        "a",
        "b",
        "c",
        "d",
        "e",
    ]

    with pytest.raises(QuestionWorkflowError):
        record_review(version, ReviewOutcome.APPROVED, reviewer=reviewer)
    with pytest.raises(QuestionWorkflowError):
        publish_version(version, publisher=admin)
    assert QuestionReview.objects.count() == 0

    submit_for_review(version)
    version.refresh_from_db()
    assert version.state == QuestionState.IN_REVIEW
    with pytest.raises(QuestionWorkflowError):
        submit_for_review(version)

    with pytest.raises(QuestionPermissionError):
        record_review(version, ReviewOutcome.APPROVED, reviewer=author)
    with pytest.raises(QuestionPermissionError):
        record_review(version, ReviewOutcome.APPROVED, reviewer=student)
    with pytest.raises(QuestionPermissionError):
        record_review(version, ReviewOutcome.APPROVED, reviewer=None)
    assert QuestionReview.objects.count() == 0

    for outcome in (ReviewOutcome.REJECTED, ReviewOutcome.CHANGES_REQUESTED):
        for actor in (student, None):
            with pytest.raises(QuestionPermissionError):
                record_review(version, outcome, reviewer=actor)

    stale = QuestionVersion.objects.get(pk=version.pk)
    review = record_review(
        version, ReviewOutcome.APPROVED, reviewer=reviewer, note="Rubrica íntegra."
    )
    with pytest.raises(QuestionWorkflowError):
        record_review(stale, ReviewOutcome.APPROVED, reviewer=reviewer)
    assert review.outcome == ReviewOutcome.APPROVED
    assert review.reviewer_id == reviewer.pk
    version.refresh_from_db()
    assert version.state == QuestionState.APPROVED
    assert version.approved_by_id == reviewer.pk

    with pytest.raises(QuestionWorkflowError):
        record_review(version, ReviewOutcome.APPROVED, reviewer=reviewer)
    with pytest.raises(QuestionPermissionError):
        publish_version(version, publisher=reviewer)
    with pytest.raises(QuestionPermissionError):
        publish_version(version, publisher=student)
    with pytest.raises(QuestionPermissionError):
        publish_version(version, publisher=None)
    version.refresh_from_db()
    assert version.state == QuestionState.APPROVED

    publish_version(version, publisher=admin)
    version.refresh_from_db()
    assert version.state == QuestionState.PUBLISHED
    assert version.published_at is not None
    assert version.approved_by_id == reviewer.pk

    assert selectable_versions().filter(pk=version.pk).exists()
    Asset.objects.filter(pk=version.source_asset_id).update(can_adapt=False)
    assert not selectable_versions().filter(pk=version.pk).exists()
    Asset.objects.filter(pk=version.source_asset_id).update(can_adapt=True)
    assert selectable_versions().filter(pk=version.pk).exists()

    version.stem = "Alteração após publicação."
    with pytest.raises(ValidationError):
        version.save()
    version.refresh_from_db()
    locked = version.choices.first()
    assert locked is not None
    locked.text = "Alteração após publicação."
    with pytest.raises(ValidationError):
        locked.save()
    locked.refresh_from_db()
    assert locked.text != "Alteração após publicação."

    page = AssetPage.objects.get(
        asset_id=version.source_asset_id, physical_index=version.source_page_index
    )
    AssetPage.objects.filter(pk=page.pk).update(section="Outra seção")
    assert not selectable_versions().filter(pk=version.pk).exists()
    page.save()
    assert selectable_versions().filter(pk=version.pk).exists()

    with pytest.raises(QuestionPermissionError):
        retire_version(version, actor=student)
    version.refresh_from_db()
    assert version.state == QuestionState.PUBLISHED

    retire_version(version, actor=reviewer)
    version.refresh_from_db()
    assert version.state == QuestionState.RETIRED
    assert retire_version(version, actor=reviewer).state == QuestionState.RETIRED
    assert version.choices.count() == 5
    assert version.reviews.count() == 1
    with pytest.raises(ValidationError):
        version.delete()

    second = _create_version(
        ctx,
        external_id="prod-Q-02",
        version_number=2,
        stem="Segundo cenário exige contenção proporcional sem apagar evidências.",
        choices=_choices(" variante"),
        author=author,
    )
    submit_for_review(second)
    second.refresh_from_db()
    changes = record_review(
        second, ReviewOutcome.CHANGES_REQUESTED, reviewer=reviewer, note="Ajustar fonte."
    )
    assert changes.outcome == ReviewOutcome.CHANGES_REQUESTED
    second.refresh_from_db()
    assert second.state == QuestionState.DRAFT
    second.stem = "Segundo cenário revisado exige contenção proporcional sem apagar evidências."
    second.save()
    submit_for_review(second)
    rejected = record_review(
        second, ReviewOutcome.REJECTED, reviewer=reviewer, note="Fora do escopo."
    )
    assert rejected.outcome == ReviewOutcome.REJECTED
    second.refresh_from_db()
    assert second.state == QuestionState.RETIRED
    with pytest.raises(ValidationError):
        second.delete()


@pytest.mark.django_db
@override_settings(DEMO_MODE=False)
def test_question_version_and_choices_are_immutable_outside_draft() -> None:
    ctx = _production_context("imut")
    version = _create_version(ctx)
    version.stem = "Enunciado ajustado ainda em rascunho."
    version.save()
    version.refresh_from_db()
    assert version.stem == "Enunciado ajustado ainda em rascunho."

    choice = version.choices.get(opaque_id="a")
    choice.text = "Texto ajustado em rascunho"
    choice.save()
    choice.refresh_from_db()
    assert choice.text == "Texto ajustado em rascunho"

    version.state = QuestionState.PUBLISHED
    with pytest.raises(ValidationError) as excinfo:
        version.save()
    assert "state" in excinfo.value.message_dict
    version.refresh_from_db()
    assert version.state == QuestionState.DRAFT

    submit_for_review(version)
    version.refresh_from_db()
    assert version.state == QuestionState.IN_REVIEW

    version.stem = "Tentativa de alteração fora do rascunho."
    with pytest.raises(ValidationError) as excinfo:
        version.save()
    assert "content" in excinfo.value.message_dict
    version.refresh_from_db()

    version.external_id = "prod-IMUT-alterado"
    with pytest.raises(ValidationError) as excinfo:
        version.save()
    assert "identity" in excinfo.value.message_dict
    version.refresh_from_db()

    version.state = QuestionState.PUBLISHED
    with pytest.raises(ValidationError) as excinfo:
        version.save()
    assert "state" in excinfo.value.message_dict
    version.refresh_from_db()

    with pytest.raises(ValidationError):
        version.delete()

    locked_choice = version.choices.get(opaque_id="b")
    original_text = locked_choice.text
    locked_choice.text = "Texto proibido após revisão"
    with pytest.raises(ValidationError):
        locked_choice.save()
    locked_choice.refresh_from_db()
    assert locked_choice.text == original_text

    with pytest.raises(ValidationError):
        locked_choice.delete()
    with pytest.raises(ValidationError):
        QuestionChoice.objects.create(
            version=version,
            opaque_id="z",
            text="Alternativa extra",
            score=0,
            rationale="Justificativa extra para teste.",
        )

    draft = _create_version(
        ctx,
        external_id="prod-IMUT-DRAFT",
        version_number=3,
        stem="Rascunho descartável para exclusão.",
        choices=_choices(" descartável"),
    )
    draft_pk = draft.pk
    draft.delete()
    assert not QuestionVersion.objects.filter(pk=draft_pk).exists()

    with pytest.raises(ValidationError):
        QuestionVersion.objects.create(
            family=ctx.family,
            edition=ctx.book.edition,
            external_id="prod-IMUT-orm",
            version=2,
            state=QuestionState.APPROVED,
            difficulty=Difficulty.EASY,
            objective=ctx.objective,
            stem="Criada fora do fluxo editorial.",
            explanation="Explicação privada.",
            source_asset=ctx.asset,
            origin=Origin.PRODUCTION,
        )
    with pytest.raises(ValidationError):
        QuestionVersion.objects.create(
            family=ctx.family,
            edition=ctx.book.edition,
            external_id="prod-IMUT-orm",
            version=4,
            state=QuestionState.DRAFT,
            difficulty=Difficulty.EASY,
            objective=ctx.objective,
            stem="Criada com data de publicação em rascunho.",
            explanation="Explicação privada.",
            source_asset=ctx.asset,
            origin=Origin.PRODUCTION,
            published_at=timezone.now(),
        )
    assert not QuestionVersion.objects.filter(external_id__startswith="prod-IMUT-orm").exists()


@pytest.mark.django_db
def test_rubric_validation_rejects_incomplete_or_repeated_choices() -> None:
    valid = _choices()
    prepared = sanitize_choice_payload(valid)
    assert [item["position"] for item in prepared] == [1, 2, 3, 4, 5]
    assert {item["score"] for item in prepared} == {0, 20, 50, 75, 100}
    assert prepared[0]["opaque_id"] == "a"

    for field in ("id", "text", "rationale", "score"):
        invalid = copy.deepcopy(valid)
        invalid[0][field] = None
        with pytest.raises(QuestionValidationError):
            sanitize_choice_payload(invalid)

    def drop_last(payload: list[dict[str, Any]]) -> None:
        payload.pop()

    def repeat_score(payload: list[dict[str, Any]]) -> None:
        payload[4]["score"] = 100

    def invalid_score(payload: list[dict[str, Any]]) -> None:
        payload[4]["score"] = 10

    def bool_score(payload: list[dict[str, Any]]) -> None:
        payload[0]["score"] = True

    def short_rationale(payload: list[dict[str, Any]]) -> None:
        payload[1]["rationale"] = "ok"

    def duplicate_text(payload: list[dict[str, Any]]) -> None:
        payload[1]["text"] = "aprovar, de imediato sem verificar!!!"

    def duplicate_accented_text(payload: list[dict[str, Any]]) -> None:
        payload[1]["text"] = "CONFIRMAR por canal cadastrado antes de agir"

    def blank_id(payload: list[dict[str, Any]]) -> None:
        payload[0]["id"] = "  "

    def spaced_id(payload: list[dict[str, Any]]) -> None:
        payload[0]["id"] = "a b"

    def duplicate_id(payload: list[dict[str, Any]]) -> None:
        payload[1]["id"] = "a"

    cases = [
        (drop_last, "choices"),
        (repeat_score, "scores"),
        (invalid_score, "scores"),
        (bool_score, "scores"),
        (short_rationale, "rationale"),
        (duplicate_text, "choice_texts"),
        (duplicate_accented_text, "choice_texts"),
        (blank_id, "choice_ids"),
        (spaced_id, "choice_ids"),
        (duplicate_id, "choice_ids"),
    ]
    for mutate, expected_key in cases:
        payload = copy.deepcopy(valid)
        mutate(payload)
        with pytest.raises(QuestionValidationError) as excinfo:
            sanitize_choice_payload(payload)
        assert expected_key in excinfo.value.errors, expected_key


def _duplicate_variant_choices() -> list[dict[str, Any]]:
    transforms = {
        "a": "APROVAR de imediato sem verificar!!",
        "b": "encaminhar sem registro.",
        "c": "pedir confirmacao apenas por e-mail novo",
        "d": "confirmar por canal cadastrado antes de agir",
        "e": "suspender tudo ate a diretoria responder",
    }
    return [{**item, "text": transforms[item["id"]]} for item in reversed(_choices())]


@pytest.mark.django_db
def test_duplicate_detection_ignores_case_accents_and_option_order() -> None:
    ctx = _production_context("dupli")
    first = _create_version(
        ctx,
        external_id="prod-DUP-01",
        stem="Política de acesso exige confirmação por canal independente.",
    )
    assert first.choices.count() == 5
    other_family = QuestionFamily.objects.create(
        chapter=ctx.chapter, code="dupli-fam-02", origin=Origin.PRODUCTION
    )

    with pytest.raises(QuestionValidationError) as excinfo:
        _create_version(
            ctx,
            family=other_family,
            external_id="prod-DUP-02",
            stem="politica de acesso exige confirmacao por canal independente",
            choices=_duplicate_variant_choices(),
        )
    assert "duplicate" in excinfo.value.errors
    assert all("prod-DUP-01" in message for message in excinfo.value.errors["duplicate"])
    assert not QuestionVersion.objects.filter(external_id="prod-DUP-02").exists()
    assert other_family.versions.count() == 0

    different_stem = "Outro cenário distinto não repete a política anterior."
    allowed = _create_version(
        ctx,
        family=other_family,
        external_id="prod-DUP-03",
        stem=different_stem,
        choices=_choices(" variante"),
    )
    assert allowed.pk != first.pk


def _source_error(ctx: ProductionContext, **overrides: Any) -> dict[str, list[str]]:
    with pytest.raises(QuestionValidationError) as excinfo:
        _create_version(ctx, **overrides)
    return excinfo.value.errors


@pytest.mark.django_db
def test_version_validation_checks_source_objective_and_metadata() -> None:
    ctx = _production_context("valid")

    wrong_section = _source_error(ctx, external_id="prod-SRC-01", source_section="Seção errada")
    assert any("Seção de origem difere" in message for message in wrong_section["source"])
    assert not QuestionVersion.objects.filter(external_id="prod-SRC-01").exists()

    missing_page = _source_error(
        ctx,
        external_id="prod-SRC-02",
        source_page_index=99,
        source_page_label="99",
        source_section="Seção de origem",
    )
    assert any("Página de origem não existe" in message for message in missing_page["source"])

    wrong_label = _source_error(
        ctx,
        external_id="prod-SRC-03",
        source_page_index=1,
        source_page_label="9",
        source_section="Seção de origem",
    )
    assert any("Rótulo impresso da página difere" in message for message in wrong_label["source"])

    other_chapter = _source_error(
        ctx,
        external_id="prod-SRC-04",
        source_page_index=2,
        source_page_label="2",
        source_section="Outra seção",
    )
    assert any(
        "Página de origem pertence a outro capítulo" in message
        for message in other_chapter["source"]
    )

    restricted_asset = Asset.objects.create(
        edition=ctx.book.edition,
        external_id="valid-restrito",
        title="Ativo restrito fictício",
        kind=AssetKind.SYNTHETIC,
        origin=Origin.PRODUCTION,
        status=AssetStatus.AVAILABLE,
        rights=RightsScope.RESTRICTED,
        can_process=True,
        can_adapt=True,
        can_display=True,
        storage_key="private/restrito.md",
    )
    restricted_errors = _source_error(ctx, external_id="prod-SRC-05", source_asset=restricted_asset)
    assert any("disponível e autorizado" in message for message in restricted_errors["source"])

    objective_errors = _source_error(
        ctx, external_id="prod-OBJ-01", objective=ctx.book.objectives[1]
    )
    assert any(
        "Objetivo não pertence ao capítulo" in message for message in objective_errors["objective"]
    )

    difficulty_errors = _source_error(ctx, external_id="prod-DIF-01", difficulty="extremo")
    assert "difficulty" in difficulty_errors

    for bad_version in (0, True, -1):
        version_errors = _source_error(
            ctx,
            external_id=f"prod-VER-{bad_version}",
            version_number=bad_version,
        )
        assert "version" in version_errors

    blank_id_errors = _source_error(ctx, external_id="   ")
    assert "external_id" in blank_id_errors

    language_errors = _source_error(ctx, external_id="prod-LANG-01", language="en")
    assert any("Idioma da versão difere" in message for message in language_errors["language"])

    created = _create_version(ctx, external_id="prod-EXT-01")
    assert created.state == QuestionState.DRAFT
    duplicate_id_errors = _source_error(
        ctx,
        external_id="prod-EXT-01",
        stem="Outro enunciado distinto para testar identificador repetido.",
        choices=_choices(" outro"),
    )
    assert any(
        "Já existe versão com este identificador" in message
        for message in duplicate_id_errors["external_id"]
    )
    assert QuestionVersion.objects.filter(external_id="prod-EXT-01").count() == 1

    for external_id in (
        "prod-SRC-01",
        "prod-SRC-02",
        "prod-SRC-03",
        "prod-SRC-04",
        "prod-SRC-05",
        "prod-OBJ-01",
        "prod-DIF-01",
        "prod-LANG-01",
    ):
        assert not QuestionVersion.objects.filter(external_id=external_id).exists()


@pytest.mark.django_db
def test_seed_demo_questions_requires_demo_mode_and_valid_fixtures(tmp_path: Path) -> None:
    production = build_book("prod-qseed", origin=Origin.PRODUCTION, chapter_count=2)
    production_chapters = {chapter.position: chapter for chapter in production.chapters}
    with (
        override_settings(DEMO_MODE=False),
        pytest.raises(DemoQuestionError, match="DEMO_MODE"),
    ):
        seed_demo_questions(production.edition, production_chapters)
    with (
        override_settings(DEMO_MODE=True),
        pytest.raises(DemoQuestionError, match="edição de demonstração"),
    ):
        seed_demo_questions(production.edition, production_chapters)

    demo = build_book("demo-qseed", origin=Origin.DEMO, chapter_count=2)
    demo_chapters = {chapter.position: chapter for chapter in demo.chapters}
    with override_settings(DEMO_MODE=True):
        with pytest.raises(DemoQuestionError, match="Fixture demo ausente"):
            seed_demo_questions(demo.edition, demo_chapters, data_dir=tmp_path)

        for filename in DEMO_FILES.values():
            lines = (DATA_DIR / filename).read_text(encoding="utf-8").splitlines()
            (tmp_path / filename).write_text(lines[0] + "\n", encoding="utf-8")
        with pytest.raises(DemoQuestionError, match="40 famílias"):
            seed_demo_questions(demo.edition, demo_chapters, data_dir=tmp_path)

    assert QuestionFamily.objects.count() == 0
    assert QuestionVersion.objects.count() == 0
    assert QuestionChoice.objects.count() == 0

    first_row = json.loads((DATA_DIR / DEMO_FILES[1]).read_text(encoding="utf-8").splitlines()[0])
    first_row["status"] = "published"
    bad_rows_file = tmp_path / "ruim.jsonl"
    bad_rows_file.write_text(json.dumps(first_row, ensure_ascii=False) + "\n", encoding="utf-8")
    with pytest.raises(DemoQuestionError, match="rascunho"):
        load_demo_rows(bad_rows_file)


@pytest.mark.django_db(transaction=True)
@override_settings(DEMO_MODE=False)
def test_only_one_concurrent_review_is_recorded() -> None:
    if connection.vendor != "postgresql":
        pytest.skip("Requer bloqueio de linhas do PostgreSQL")
    version = _create_version(_production_context("parecer-paralelo"))
    submit_for_review(version)
    reviewers = [_user_with_role(f"revisor_paralelo_{i}", Role.REVIEWER) for i in range(2)]
    barrier = Barrier(2, timeout=10)

    def review_once(user: User) -> bool:
        try:
            snapshot = QuestionVersion.objects.get(pk=version.pk)
            barrier.wait()
            record_review(snapshot, ReviewOutcome.APPROVED, reviewer=user)
            return True
        except QuestionWorkflowError:
            return False
        finally:
            connections.close_all()

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(review_once, reviewers, timeout=25)) == [False, True]
    version.refresh_from_db()
    assert version.state == QuestionState.APPROVED
    assert version.reviews.get().reviewer_id == version.approved_by_id
