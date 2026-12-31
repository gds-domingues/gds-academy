"""Agregação anônima de conclusão de membros de uma turma já filtrada."""

from collections.abc import Iterable, Mapping


def summarize(rows: Iterable[Mapping[str, object]]) -> dict[str, object]:
    """Resume a conclusão por membro distinto sem expor identidades ou extras.

    Cada registro deve conter ``member`` (texto não vazio) e ``completed``.
    Registros repetidos para o mesmo membro são unificados e o membro consta
    como concluinte se qualquer um deles trouxer ``completed is True``.
    Grupos com menos de 5 membros distintos são ocultados por completo.
    """
    distinct: dict[str, bool] = {}
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        member = row.get("member")
        if not isinstance(member, str) or not member.strip():
            continue
        completed = row.get("completed") is True
        distinct[member] = distinct.get(member, False) or completed

    total = len(distinct)
    if total < 5:
        return {"hidden": True}

    completed_total = sum(1 for done in distinct.values() if done)
    percent = round(completed_total * 100 / total, 1)
    return {
        "hidden": False,
        "total": total,
        "completed": completed_total,
        "percent": float(percent),
    }
