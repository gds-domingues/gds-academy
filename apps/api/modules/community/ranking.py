"""Ranking público da turma, restrito a perfis elegíveis e sem dados privados."""

from collections.abc import Mapping, Sequence


def leaderboard(rows: Sequence[Mapping[str, object]]) -> list[dict[str, object]]:
    """Calcula a classificação por pontos, com empates no formato 1, 1, 3.

    Linhas sem os campos obrigatórios ou com sinalizações inválidas são
    descartadas (falha fechada). A entrada não é alterada e cada item do
    resultado contém apenas ``alias``, ``points`` e ``rank``.
    """
    eligible: list[tuple[str, int]] = []
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        if (
            row.get("ranked") is not True
            or row.get("active") is not True
            or row.get("blocked") is not False
        ):
            continue

        alias = row.get("alias")
        points = row.get("points")
        if not isinstance(alias, str) or not alias:
            continue
        if isinstance(points, bool) or not isinstance(points, int) or points < 0:
            continue
        eligible.append((alias, points))

    ordered = sorted(eligible, key=lambda item: (-item[1], item[0]))

    result: list[dict[str, object]] = []
    previous_points: int | None = None
    current_rank = 0
    for position, (alias, points) in enumerate(ordered, start=1):
        if points != previous_points:
            current_rank = position
            previous_points = points
        result.append({"alias": alias, "points": points, "rank": current_rank})
    return result
