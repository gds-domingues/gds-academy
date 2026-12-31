"""Validação de rubricas, fontes locais, duplicatas exatas e versões."""

from __future__ import annotations

import hashlib
import re
import unicodedata
from collections import Counter
from collections.abc import Mapping, Sequence
from typing import Any

from modules.catalog.models import ChapterObjective
from modules.content.models import AssetKind, RightsScope
from modules.content.services import asset_is_usable

from .models import (
    ALLOWED_SCORES,
    Difficulty,
    QuestionKind,
    QuestionState,
    QuestionVersion,
)

MIN_RATIONALE_LENGTH = 8
TOKEN_RE = re.compile(r"^[A-Za-z0-9_-]{1,16}$")
PUNCTUATION_RE = re.compile(r"[^a-z0-9]+")


class QuestionError(ValueError):
    """Erro base do domínio de questões."""


class QuestionValidationError(QuestionError):
    """Falha de integridade com mapa campo -> mensagens."""

    def __init__(self, errors: Mapping[str, Sequence[str]]) -> None:
        self.errors = {key: list(value) for key, value in errors.items()}
        message = "; ".join(msg for messages in self.errors.values() for msg in messages)
        super().__init__(message or "Versão de questão inválida.")


class QuestionPermissionError(QuestionError):
    """Operação editorial não autorizada ou fora do modo de demonstração."""


class QuestionWorkflowError(QuestionError):
    """Transição de estado incompatível com o fluxo editorial."""


def normalize_text(value: str) -> str:
    """Normaliza texto para comparação sem depender de caixa, acento ou pontuação."""

    decomposed = unicodedata.normalize("NFKD", value or "")
    without_marks = "".join(char for char in decomposed if not unicodedata.combining(char))
    return PUNCTUATION_RE.sub(" ", without_marks.casefold()).strip()


def normalize_option_texts(texts: Sequence[str]) -> tuple[str, ...]:
    """Conjunto ordenado de alternativas normalizadas, independente da ordem."""

    return tuple(sorted(normalize_text(text) for text in texts))


def content_fingerprint(stem: str, option_texts: Sequence[str]) -> str:
    """Impressão digital de enunciado e alternativas sem depender da ordem delas."""

    payload = "|".join([normalize_text(stem), *normalize_option_texts(option_texts)])
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _choice_id(choice: Mapping[str, Any]) -> str:
    raw = choice.get("id", choice.get("opaque_id", ""))
    return raw.strip() if isinstance(raw, str) else ""


def collect_rubric_errors(choices: Sequence[Mapping[str, Any]]) -> dict[str, list[str]]:
    """Confere cinco alternativas distintas com uma ocorrência de 0/20/50/75/100."""

    errors: dict[str, list[str]] = {}
    if len(choices) != 5:
        errors.setdefault("choices", []).append("A questão deve ter exatamente cinco alternativas.")

    ids: list[str] = []
    texts: list[str] = []
    scores: list[int] = []
    rationale_errors = False
    for choice in choices:
        token = _choice_id(choice)
        if not TOKEN_RE.fullmatch(token):
            errors.setdefault("choice_ids", []).append(
                "Cada alternativa precisa de identificador estável de 1 a 16 caracteres."
            )
        ids.append(token)

        raw_text = choice.get("text")
        text = raw_text.strip() if isinstance(raw_text, str) else ""
        if not normalize_text(text):
            errors.setdefault("choice_texts", []).append("Alternativa sem texto válido.")
        texts.append(text)

        raw_score = choice.get("score")
        if isinstance(raw_score, bool) or not isinstance(raw_score, int):
            errors.setdefault("scores", []).append("A pontuação deve ser inteira.")
        elif raw_score not in ALLOWED_SCORES:
            errors.setdefault("scores", []).append(
                "A pontuação deve estar em 0, 20, 50, 75 ou 100."
            )
        else:
            scores.append(raw_score)

        rationale = choice.get("rationale")
        if not isinstance(rationale, str) or len(rationale.strip()) < MIN_RATIONALE_LENGTH:
            rationale_errors = True
    if rationale_errors:
        errors.setdefault("rationale", []).append(
            "Cada alternativa exige justificativa própria e legível."
        )

    if len(set(ids)) != len(ids) or not all(ids):
        errors.setdefault("choice_ids", []).append(
            "Identificadores das alternativas devem ser únicos."
        )
    normalized_texts = [normalize_text(text) for text in texts]
    if len(set(normalized_texts)) != len(normalized_texts) or not all(normalized_texts):
        errors.setdefault("choice_texts", []).append(
            "As cinco alternativas precisam ter textos distintos."
        )
    if len(choices) == 5 and len(scores) == 5:
        counts = Counter(scores)
        if set(counts) != set(ALLOWED_SCORES) or any(count != 1 for count in counts.values()):
            errors.setdefault("scores", []).append(
                "É obrigatória exatamente uma alternativa com cada peso 0, 20, 50, 75 e 100."
            )
    return errors


def validate_rubric_choices(choices: Sequence[Mapping[str, Any]]) -> None:
    errors = collect_rubric_errors(choices)
    if errors:
        raise QuestionValidationError(errors)


def collect_source_payload_errors(source: Mapping[str, Any]) -> dict[str, list[str]]:
    errors: dict[str, list[str]] = {}
    if not isinstance(source, Mapping):
        return {"source": ["A fonte local deve ser um objeto."]}
    asset_id = source.get("asset_id")
    if not isinstance(asset_id, str) or not asset_id.strip():
        errors.setdefault("source", []).append("Informe o ativo local de origem.")
    if source.get("kind") not in AssetKind.values:
        errors.setdefault("source", []).append("Tipo de fonte local inválido.")
    if source.get("rights") not in RightsScope.values:
        errors.setdefault("source", []).append("Direitos da fonte local inválidos.")
    page_index = source.get("page_index")
    if page_index is not None and (
        isinstance(page_index, bool) or not isinstance(page_index, int) or page_index < 1
    ):
        errors.setdefault("source", []).append("Página física deve ser inteira a partir de 1.")
    if not isinstance(source.get("section"), str) or not str(source.get("section")).strip():
        errors.setdefault("source", []).append("Informe a seção de origem.")
    return errors


def sanitize_choice_payload(
    choices: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    """Valida e normaliza alternativas para criação no rascunho."""

    errors = collect_rubric_errors(choices)
    if errors:
        raise QuestionValidationError(errors)
    prepared: list[dict[str, Any]] = []
    for index, choice in enumerate(choices, start=1):
        prepared.append(
            {
                "opaque_id": _choice_id(choice),
                "text": str(choice["text"]).strip(),
                "score": int(choice["score"]),
                "rationale": str(choice["rationale"]).strip(),
                "position": index,
            }
        )
    return prepared


def validate_version_payload(version: QuestionVersion) -> None:
    """Valida uma versão persistida contra rubrica, objetivo e fonte local."""

    errors: dict[str, list[str]] = {}
    family = version.family
    edition = version.edition
    chapter = family.chapter

    if version.edition_id != chapter.edition_id:
        errors.setdefault("edition", []).append("A edição deve coincidir com a do capítulo.")
    if version.origin != family.origin or version.origin != edition.book.origin:
        errors.setdefault("origin", []).append("Família, versão e livro devem ter a mesma origem.")
    if version.language != edition.language:
        errors.setdefault("language", []).append("Idioma da versão difere do idioma da edição.")
    if version.kind != QuestionKind.DECISION:
        errors.setdefault("kind", []).append(
            "O piloto aceita apenas decisões de cinco alternativas."
        )
    if version.difficulty not in Difficulty.values:
        errors.setdefault("difficulty", []).append("Dificuldade inválida.")
    if version.state not in QuestionState.values:
        errors.setdefault("state", []).append("Estado editorial inválido.")
    if not normalize_text(version.stem):
        errors.setdefault("stem", []).append("Enunciado obrigatório.")
    if not version.explanation.strip():
        errors.setdefault("explanation", []).append("Explicação privada obrigatória.")
    if not isinstance(version.tags, list) or any(not isinstance(tag, str) for tag in version.tags):
        errors.setdefault("tags", []).append("Etiquetas devem ser uma lista de textos.")

    objective = version.objective
    if objective.origin != version.origin:
        errors.setdefault("objective", []).append("Objetivo deve ter a mesma origem da versão.")
    if not ChapterObjective.objects.filter(chapter=chapter, objective=objective).exists():
        errors.setdefault("objective", []).append("Objetivo não pertence ao capítulo da família.")

    asset = version.source_asset
    if asset.edition_id != edition.pk:
        errors.setdefault("source", []).append("Ativo de origem deve pertencer à mesma edição.")
    if asset.origin != version.origin:
        errors.setdefault("source", []).append("Ativo de origem deve ter a mesma origem.")
    if not asset_is_usable(asset, require_adapt=True):
        errors.setdefault("source", []).append(
            "Ativo de origem precisa estar disponível e autorizado para adaptação e exibição."
        )
    if not version.source_section.strip():
        errors.setdefault("source", []).append("Seção de origem obrigatória.")
    if version.source_page_index is not None:
        page = asset.pages.filter(physical_index=version.source_page_index).first()
        if page is None:
            errors.setdefault("source", []).append("Página de origem não existe no ativo.")
        else:
            if page.chapter_id is not None and page.chapter_id != chapter.pk:
                errors.setdefault("source", []).append(
                    "Página de origem pertence a outro capítulo."
                )
            if (
                version.source_page_label
                and page.printed_label
                and version.source_page_label != page.printed_label
            ):
                errors.setdefault("source", []).append(
                    "Rótulo impresso da página difere do inventário."
                )
            if page.section.strip() and version.source_section.strip() != page.section.strip():
                errors.setdefault("source", []).append(
                    "Seção de origem difere da seção da página no inventário."
                )

    choice_rows = list(version.choices.all())
    choice_payload = [
        {
            "id": choice.opaque_id,
            "text": choice.text,
            "score": choice.score,
            "rationale": choice.rationale,
        }
        for choice in choice_rows
    ]
    errors.update(collect_rubric_errors(choice_payload))
    if errors:
        raise QuestionValidationError(errors)


def find_duplicate_version(
    *,
    edition_id: Any,
    stem: str,
    option_texts: Sequence[str],
    exclude_version_id: Any = None,
) -> QuestionVersion | None:
    """Localiza duplicata exata normalizada na mesma edição, ignorando ordem das opções."""

    fingerprint = content_fingerprint(stem, option_texts)
    target_stem = normalize_text(stem)
    queryset = QuestionVersion.objects.filter(edition_id=edition_id)
    if exclude_version_id is not None:
        queryset = queryset.exclude(pk=exclude_version_id)
    for version in queryset.only("stem").order_by("created_at", "id").iterator():
        if normalize_text(version.stem) != target_stem:
            continue
        texts = list(version.choices.values_list("text", flat=True))
        if content_fingerprint(version.stem, texts) == fingerprint:
            return version
    return None


def version_matches_payload(version: QuestionVersion, row: Mapping[str, Any]) -> bool:
    """Confere se uma versão persistida corresponde à linha sintética de origem."""

    options = row.get("options")
    if not isinstance(options, list):
        return False
    if normalize_text(version.stem) != normalize_text(str(row.get("stem", ""))):
        return False
    if version.difficulty != row.get("difficulty"):
        return False
    if version.explanation.strip() != str(row.get("explanation", "")).strip():
        return False
    expected = sorted(
        (
            str(option.get("id", "")),
            normalize_text(str(option.get("text", ""))),
            int(option.get("score", -1)),
            str(option.get("rationale", "")).strip(),
        )
        for option in options
    )
    actual = sorted(
        (
            choice.opaque_id,
            normalize_text(choice.text),
            choice.score,
            choice.rationale.strip(),
        )
        for choice in version.choices.all()
    )
    return expected == actual
