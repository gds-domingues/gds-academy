"""Carga idempotente do lote sintético de questões da cooperativa Ipê."""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from django.db import transaction

from modules.accounts.policies import demo_mode_enabled
from modules.catalog.models import Chapter, ChapterObjective, Edition, Objective, Origin
from modules.content.models import Asset

from .matrix import CHAPTER_BANK_MATRIX
from .models import QuestionChoice, QuestionFamily, QuestionState, QuestionVersion, ReviewOutcome
from .services import (
    create_question_version,
    publish_version,
    record_review,
    submit_for_review,
)
from .validation import (
    collect_rubric_errors,
    collect_source_payload_errors,
    content_fingerprint,
    normalize_text,
    validate_version_payload,
    version_matches_payload,
)

DATA_DIR = Path(__file__).resolve().parent / "data"
DEMO_BATCH = "demo-lote-01"
DEMO_EDITION_KEY = "demo-v1"
DEMO_CHAPTER_KEYS: dict[int, str] = {1: "demo-c01", 2: "demo-c02"}
DEMO_FILES: dict[int, str] = {
    1: "demo_seguranca_mais_a.jsonl",
    2: "demo_seguranca_mais_b.jsonl",
}
DEMO_ROWS_PER_CHAPTER = 40


class DemoQuestionError(ValueError):
    """Fixtures de questões demo inválidas ou fora do modo de demonstração."""


@dataclass(frozen=True)
class DemoQuestionResult:
    families: int
    versions: int
    choices: int
    published: int
    created: int


def _row_errors(row: Mapping[str, Any]) -> dict[str, list[str]]:
    errors: dict[str, list[str]] = {}
    for field in (
        "external_id",
        "edition_id",
        "chapter_id",
        "objective_id",
        "difficulty",
        "language",
        "stem",
        "explanation",
    ):
        if not isinstance(row.get(field), str) or not row[field].strip():
            errors.setdefault(field, []).append("Campo textual obrigatório.")
    if row.get("schema_version") != 1:
        errors.setdefault("schema_version", []).append("Schema deve ser 1.")
    if isinstance(row.get("version"), bool) or not isinstance(row.get("version"), int):
        errors.setdefault("version", []).append("Versão deve ser inteira.")
    elif row["version"] < 1:
        errors.setdefault("version", []).append("Versão deve ser positiva.")
    if row.get("status") != "draft":
        errors.setdefault("status", []).append("Importação sempre começa em rascunho.")
    tags = row.get("tags")
    if not isinstance(tags, list) or any(not isinstance(tag, str) for tag in tags):
        errors.setdefault("tags", []).append("Etiquetas devem ser lista de textos.")
    options = row.get("options")
    if not isinstance(options, list):
        errors.setdefault("options", []).append("Alternativas devem ser lista.")
    elif any(not isinstance(option, dict) for option in options):
        errors.setdefault("options", []).append("Cada alternativa deve ser um objeto.")
    else:
        rubric_errors = collect_rubric_errors(options)
        for key, messages in rubric_errors.items():
            errors.setdefault(key, []).extend(messages)
    source = row.get("source")
    if isinstance(source, Mapping):
        for key, messages in collect_source_payload_errors(source).items():
            errors.setdefault(key, []).extend(messages)
    else:
        errors.setdefault("source", []).append("Fonte local obrigatória.")
    return errors


def load_demo_rows(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line_number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise DemoQuestionError(f"JSON inválido em {path.name}:{line_number}.") from exc
        if not isinstance(row, dict):
            raise DemoQuestionError(f"Linha {line_number} não é um objeto JSON.")
        errors = _row_errors(row)
        if errors:
            first_key = sorted(errors)[0]
            raise DemoQuestionError(
                f"Linha {line_number} inválida ({first_key}): {errors[first_key][0]}"
            )
        rows.append(row)
    return rows


def _validate_chapter_rows(rows: list[dict[str, Any]], chapter: Chapter) -> None:
    if len(rows) != DEMO_ROWS_PER_CHAPTER:
        raise DemoQuestionError(
            f"Capítulo {chapter.position} deve ter {DEMO_ROWS_PER_CHAPTER} famílias; "
            f"recebeu {len(rows)}."
        )
    counts = Counter(row["difficulty"] for row in rows)
    if dict(counts) != CHAPTER_BANK_MATRIX:
        raise DemoQuestionError(
            f"Matriz de dificuldade inválida no capítulo {chapter.position}: {dict(counts)}."
        )
    external_ids = [row["external_id"] for row in rows]
    if len(set(external_ids)) != len(external_ids):
        raise DemoQuestionError("Identificadores externos repetidos no lote demo.")
    allowed_objectives = set(
        ChapterObjective.objects.filter(chapter=chapter).values_list("objective__code", flat=True)
    )
    unknown = {row["objective_id"] for row in rows} - allowed_objectives
    if unknown:
        raise DemoQuestionError(
            f"Objetivos fora do capítulo {chapter.position}: {sorted(unknown)}."
        )


def _validate_global_uniqueness(all_rows: list[dict[str, Any]]) -> None:
    external_ids = [row["external_id"] for row in all_rows]
    if len(set(external_ids)) != len(external_ids):
        raise DemoQuestionError("Identificador externo repetido entre capítulos.")
    stems = [normalize_text(row["stem"]) for row in all_rows]
    if len(set(stems)) != len(stems):
        raise DemoQuestionError("Enunciados normalizados repetidos no lote demo.")
    fingerprints = [
        content_fingerprint(row["stem"], [option["text"] for option in row["options"]])
        for row in all_rows
    ]
    if len(set(fingerprints)) != len(fingerprints):
        raise DemoQuestionError("Conteúdo normalizado repetido no lote demo.")


def _ensure_version_matches(
    version: QuestionVersion,
    row: Mapping[str, Any],
    *,
    objective: Objective,
    asset: Asset,
) -> None:
    source = row["source"]
    if not version_matches_payload(version, row):
        raise DemoQuestionError(
            f"Versão demo {row['external_id']} diverge do lote atual; crie outra versão."
        )
    mismatches = (
        version.objective_id != objective.pk
        or version.source_asset_id != asset.pk
        or version.source_page_index != source.get("page_index")
        or version.source_page_label != str(source.get("page_label", "")).strip()
        or version.source_section != str(source["section"]).strip()
        or version.batch != DEMO_BATCH
        or list(version.tags) != list(row["tags"])
    )
    if mismatches:
        raise DemoQuestionError(
            f"Versão demo {row['external_id']} diverge na fonte ou metadados; crie outra versão."
        )


@transaction.atomic
def seed_demo_questions(
    edition: Edition,
    chapters_by_position: dict[int, Chapter],
    *,
    data_dir: Path | None = None,
) -> DemoQuestionResult:
    """Carrega, revisa e publica o lote demo; repetir não cria cópias."""

    if not demo_mode_enabled():
        raise DemoQuestionError("Lote de questões demo exige DEMO_MODE ativo.")
    if edition.book.origin != Origin.DEMO:
        raise DemoQuestionError("Questões demo só podem ser vinculadas a edição de demonstração.")

    source_dir = data_dir or DATA_DIR
    rows_by_position: dict[int, list[dict[str, Any]]] = {}
    all_rows: list[dict[str, Any]] = []
    for position, filename in DEMO_FILES.items():
        row_path = source_dir / filename
        if not row_path.is_file():
            raise DemoQuestionError(f"Fixture demo ausente: {filename}.")
        rows = load_demo_rows(row_path)
        rows_by_position[position] = rows
        all_rows.extend(rows)

    for position, rows in rows_by_position.items():
        chapter = chapters_by_position.get(position)
        if chapter is None or chapter.edition_id != edition.pk:
            raise DemoQuestionError("Capítulo demo inexistente para o lote de questões.")
        if chapter.position != position:
            raise DemoQuestionError("Posição de capítulo inesperada no lote demo.")
        for row in rows:
            if row["chapter_id"] != DEMO_CHAPTER_KEYS[position]:
                raise DemoQuestionError("Capítulo do JSONL não corresponde à posição do arquivo.")
            if row["edition_id"] != DEMO_EDITION_KEY:
                raise DemoQuestionError("Chave de edição inesperada no lote demo.")
            if row["language"] != edition.language:
                raise DemoQuestionError("Idioma do item difere do idioma da edição demo.")
        _validate_chapter_rows(rows, chapter)
    _validate_global_uniqueness(all_rows)

    created = 0
    for position, rows in rows_by_position.items():
        chapter = chapters_by_position[position]
        for row in rows:
            source = row["source"]
            objective = Objective.objects.filter(
                code=row["objective_id"], origin=Origin.DEMO
            ).first()
            if objective is None:
                raise DemoQuestionError(f"Objetivo demo ausente: {row['objective_id']}.")
            asset = Asset.objects.filter(
                edition=edition, external_id=source["asset_id"], origin=Origin.DEMO
            ).first()
            if asset is None:
                raise DemoQuestionError(f"Ativo demo ausente: {source['asset_id']}.")
            if source["kind"] != asset.kind or source["rights"] != asset.rights:
                raise DemoQuestionError(
                    f"Fonte de {row['external_id']} difere do inventário local."
                )

            family = QuestionFamily.objects.filter(chapter=chapter, code=row["external_id"]).first()
            if family is None:
                family = QuestionFamily.objects.create(
                    chapter=chapter, code=row["external_id"], origin=Origin.DEMO
                )
            elif family.origin != Origin.DEMO:
                raise DemoQuestionError("Família de produção não pode receber lote demo.")

            existing = QuestionVersion.objects.filter(
                family=family,
                edition=edition,
                version=row["version"],
                language=row["language"],
            ).first()
            if existing is not None:
                if existing.origin != Origin.DEMO or existing.state != QuestionState.PUBLISHED:
                    raise DemoQuestionError(
                        f"Versão demo {row['external_id']} existe fora do estado publicado."
                    )
                _ensure_version_matches(existing, row, objective=objective, asset=asset)
                validate_version_payload(existing)
                continue

            version = create_question_version(
                family=family,
                external_id=row["external_id"],
                version_number=row["version"],
                difficulty=row["difficulty"],
                objective=objective,
                language=row["language"],
                stem=row["stem"],
                explanation=row["explanation"],
                choices=row["options"],
                source_asset=asset,
                source_page_index=source.get("page_index"),
                source_page_label=str(source.get("page_label", "")),
                source_section=source["section"],
                tags=row["tags"],
                author=None,
                batch=DEMO_BATCH,
            )
            submit_for_review(version)
            record_review(
                version,
                ReviewOutcome.APPROVED,
                reviewer=None,
                note="Parecer sintético do lote de demonstração sob DEMO_MODE.",
            )
            publish_version(version, publisher=None)
            created += 1

    chapter_ids = [chapters_by_position[position].pk for position in rows_by_position]
    versions = QuestionVersion.objects.filter(edition=edition, family__chapter_id__in=chapter_ids)
    return DemoQuestionResult(
        families=QuestionFamily.objects.filter(chapter_id__in=chapter_ids).count(),
        versions=versions.count(),
        choices=QuestionChoice.objects.filter(version__in=versions).count(),
        published=versions.filter(state=QuestionState.PUBLISHED).count(),
        created=created,
    )
