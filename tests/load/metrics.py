"""Resumo de durações sintéticas para os testes de carga."""

from __future__ import annotations

import math
import numbers
from collections.abc import Iterable

_PERCENTILES = (("p50", 50), ("p95", 95), ("p99", 99))


def _nearest_rank(ordered: list[float], percentile: int) -> float:
    """Retorna o valor de posto mais próximo, com posto 1-indexado."""
    rank = (percentile * len(ordered) + 99) // 100
    return ordered[rank - 1]


def summarize(values: Iterable[float]) -> dict[str, int | float]:
    """Resume durações em milissegundos com percentis por posto mais próximo.

    Os percentis usam ``ceil(p * n / 100)`` sobre a lista ordenada e o
    arredondamento para duas casas é aplicado apenas ao resultado final.
    A entrada não é modificada.

    Levanta ``ValueError`` para lista vazia, valores não finitos ou negativos,
    e ``TypeError`` para valores que não sejam números reais.
    """
    if isinstance(values, (str, bytes, bytearray)):
        raise TypeError("values deve ser uma coleção de números reais")

    try:
        items = list(values)
    except TypeError as exc:
        raise TypeError("values deve ser uma coleção de números reais") from exc

    if not items:
        raise ValueError("values não pode ser vazio")

    durations: list[float] = []
    for value in items:
        if isinstance(value, bool) or not isinstance(value, numbers.Real):
            raise TypeError("cada duração deve ser um número real")
        try:
            duration = float(value)
        except (OverflowError, ValueError) as exc:
            raise ValueError("durações devem ser finitas") from exc
        if not math.isfinite(duration):
            raise ValueError("durações devem ser finitas")
        if duration < 0:
            raise ValueError("durações não podem ser negativas")
        durations.append(duration)

    ordered = sorted(durations)
    summary: dict[str, int | float] = {"n": len(ordered)}
    for name, percentile in _PERCENTILES:
        # O + 0.0 normaliza -0.0 e garante o tipo float no resultado.
        summary[name] = round(_nearest_rank(ordered, percentile), 2) + 0.0
    summary["max"] = round(ordered[-1], 2) + 0.0
    return summary
