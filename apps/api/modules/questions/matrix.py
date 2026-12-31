"""Matriz de dificuldade do capítulo e plano de duas provas disjuntas."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any
from uuid import UUID

from .models import Difficulty, QuestionVersion
from .services import selectable_versions
from .validation import QuestionError

DIFFICULTY_ORDER: tuple[str, ...] = (
    Difficulty.EASY,
    Difficulty.MEDIUM,
    Difficulty.HARD,
    Difficulty.ADVANCED,
    Difficulty.CHALLENGE,
)

# Cota de cada prova de 20 itens (3 + 7 + 6 + 3 + 1).
EXAM_MATRIX_QUOTA: dict[str, int] = {
    Difficulty.EASY: 3,
    Difficulty.MEDIUM: 7,
    Difficulty.HARD: 6,
    Difficulty.ADVANCED: 3,
    Difficulty.CHALLENGE: 1,
}

# Banco de demonstração por capítulo: 40 famílias = duas provas disjuntas.
CHAPTER_BANK_MATRIX: dict[str, int] = {
    Difficulty.EASY: 6,
    Difficulty.MEDIUM: 14,
    Difficulty.HARD: 12,
    Difficulty.ADVANCED: 6,
    Difficulty.CHALLENGE: 2,
}


class InsufficientQuestionPool(QuestionError):
    """Faltam famílias publicadas para cumprir a matriz solicitada."""

    def __init__(self, chapter_id: Any, deficits: Mapping[str, int]) -> None:
        self.chapter_id = chapter_id
        self.deficits = dict(deficits)
        detail = ", ".join(f"{key}: {value}" for key, value in self.deficits.items())
        super().__init__(f"Banco insuficiente no capítulo {chapter_id}: {detail}.")


@dataclass(frozen=True)
class ExamPlan:
    """Duas provas de 20 posições, sem repetir família dentro ou entre elas."""

    chapter_id: UUID
    exam_a: tuple[QuestionVersion, ...]
    exam_b: tuple[QuestionVersion, ...]
    quota: dict[str, int]

    @property
    def family_ids_a(self) -> tuple[UUID, ...]:
        return tuple(version.family_id for version in self.exam_a)

    @property
    def family_ids_b(self) -> tuple[UUID, ...]:
        return tuple(version.family_id for version in self.exam_b)


def count_by_difficulty(versions: Iterable[QuestionVersion]) -> dict[str, int]:
    """Contagem por dificuldade com todas as chaves da matriz presentes."""

    counts = {difficulty: 0 for difficulty in DIFFICULTY_ORDER}
    for version in versions:
        counts[version.difficulty] = counts.get(version.difficulty, 0) + 1
    return counts


def _validate_quota(quota: Mapping[str, int]) -> dict[str, int]:
    normalized: dict[str, int] = {}
    for difficulty, needed in quota.items():
        if difficulty not in DIFFICULTY_ORDER:
            raise ValueError(f"Dificuldade desconhecida na matriz: {difficulty}.")
        if isinstance(needed, bool) or not isinstance(needed, int) or needed < 0:
            raise ValueError("Cotas da matriz devem ser inteiros não negativos.")
        normalized[difficulty] = needed
    if not normalized:
        raise ValueError("A matriz precisa de ao menos uma dificuldade.")
    return normalized


def plan_disjoint_exams(
    chapter: Any,
    *,
    include_demo: bool | None = None,
    quota: Mapping[str, int] | None = None,
) -> ExamPlan:
    """Monta duas provas disjuntas respeitando a matriz e equilíbrio por objetivo.

    A distribuição alternativa por objetivo, dentro de cada dificuldade, mantém
    as duas provas determinísticas e com cobertura equilibrada dos objetivos.
    """

    quota_map = _validate_quota(quota or EXAM_MATRIX_QUOTA)
    versions = list(
        selectable_versions(chapter=chapter, include_demo=include_demo).order_by(
            "family__code", "-version", "id"
        )
    )

    unique_by_family: dict[UUID, QuestionVersion] = {}
    for version in versions:
        unique_by_family.setdefault(version.family_id, version)

    grouped: dict[str, list[QuestionVersion]] = {difficulty: [] for difficulty in DIFFICULTY_ORDER}
    for version in unique_by_family.values():
        if version.difficulty in grouped:
            grouped[version.difficulty].append(version)

    exam_a: list[QuestionVersion] = []
    exam_b: list[QuestionVersion] = []
    deficits: dict[str, int] = {}
    for difficulty in DIFFICULTY_ORDER:
        needed = quota_map.get(difficulty, 0)
        required = needed * 2
        if required == 0:
            continue
        candidates = sorted(
            grouped[difficulty],
            key=lambda item: (item.objective.code, item.family.code, item.version, str(item.pk)),
        )
        if len(candidates) < required:
            deficits[difficulty] = required - len(candidates)
            continue
        for index, version in enumerate(candidates[:required]):
            if index % 2 == 0:
                exam_a.append(version)
            else:
                exam_b.append(version)

    if deficits:
        raise InsufficientQuestionPool(chapter.pk, deficits)

    order = {difficulty: index for index, difficulty in enumerate(DIFFICULTY_ORDER)}

    def exam_order(version: QuestionVersion) -> tuple[int, str, str, int, str]:
        return (
            order.get(version.difficulty, 99),
            version.objective.code,
            version.family.code,
            version.version,
            str(version.pk),
        )

    exam_a.sort(key=exam_order)
    exam_b.sort(key=exam_order)

    families_a = [version.family_id for version in exam_a]
    families_b = [version.family_id for version in exam_b]
    expected_size = sum(quota_map.values())
    if (
        len(exam_a) != expected_size
        or len(exam_b) != expected_size
        or len(set(families_a)) != len(families_a)
        or len(set(families_b)) != len(families_b)
        or set(families_a) & set(families_b)
    ):
        raise InsufficientQuestionPool(
            chapter.pk, {"matriz": expected_size - min(len(exam_a), len(exam_b))}
        )

    return ExamPlan(
        chapter_id=chapter.pk,
        exam_a=tuple(exam_a),
        exam_b=tuple(exam_b),
        quota=quota_map,
    )
