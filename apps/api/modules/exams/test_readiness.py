"""Testes unitários para a função estimate em modules.exams.services.

Dados sintéticos conforme limiares e pesos de docs/ADAPTIVE_ENGINE.md.
Pesos: [35, 20, 15, 10, 10, 5, 5], nesta ordem:
scores, objectives, reviews, consistência, practical, timely, confidence.
"""

from __future__ import annotations

from modules.exams.services import estimate

WEIGHTS = [35, 20, 15, 10, 10, 5, 5]


def _total(parts: list[float]) -> float:
    return sum(part * weight for part, weight in zip(parts, WEIGHTS, strict=True)) / 100


def test_basico_completo():
    """Limiar básico: 3 scores, >=10 reviews, >=20 confidence e campos não vazios."""
    result = estimate(
        [80, 90, 100],
        [90],
        [100] * 10,
        [50],
        [95] * 20,
        [100] * 3,
    )
    assert result["parts"] == [90.0, 90.0, 100.0, 80.0, 50.0, 100.0, 95.0]
    assert result["total"] == _total(result["parts"])
    assert result["preliminary"] is False


def test_menos_de_tres_scores():
    """Limiar: len(scores) != 3 -> consistência indisponível."""
    result = estimate([80, 90], [90], [100] * 10, [50], [100] * 20, [100] * 3)
    assert result["parts"][3] is None
    assert result["total"] is None
    assert result["preliminary"] is True


def test_mais_de_tres_scores():
    """Limiar: len(scores) != 3 -> consistência indisponível também com 4."""
    result = estimate([80, 90, 100, 100], [90], [100] * 10, [50], [100] * 20, [100] * 3)
    assert result["total"] is None
    assert result["preliminary"] is True


def test_reviews_menos_de_dez():
    """Limiar: len(reviews) < 10."""
    result = estimate([80, 90, 100], [90], [100] * 9, [50], [100] * 20, [100] * 3)
    assert result["total"] is None
    assert result["preliminary"] is True


def test_confidence_menos_de_vinte():
    """Limiar: penúltimo argumento (confidence) tem 19 declarações."""
    result = estimate([80, 90, 100], [90], [100] * 10, [50], [100] * 19, [100] * 3)
    assert result["total"] is None
    assert result["preliminary"] is True


def test_objectives_vazio():
    """Limiar: objectives sem amostra."""
    result = estimate([80, 90, 100], [], [100] * 10, [50], [100] * 20, [100] * 3)
    assert result["total"] is None
    assert result["preliminary"] is True


def test_practical_vazio():
    """Limiar: nenhuma prática."""
    result = estimate([80, 90, 100], [90], [100] * 10, [], [100] * 20, [100] * 3)
    assert result["total"] is None
    assert result["preliminary"] is True


def test_timely_vazio():
    """Limiar: último argumento (timely) vazio."""
    result = estimate([80, 90, 100], [90], [100] * 10, [50], [100] * 20, [])
    assert result["total"] is None
    assert result["preliminary"] is True


def test_pesos_documentados():
    """Confere o total ponderado pelos pesos de ADAPTIVE_ENGINE.md."""
    result = estimate([80, 90, 100], [90], [100] * 10, [50], [100] * 20, [100] * 3)
    expected = (90 * 35 + 90 * 20 + 100 * 15 + 80 * 10 + 50 * 10 + 100 * 5 + 100 * 5) / 100
    assert result["parts"] == [90.0, 90.0, 100.0, 80.0, 50.0, 100.0, 100.0]
    assert result["total"] == expected == 87.5
