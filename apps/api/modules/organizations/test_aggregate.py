"""Testes unitários de summarize com dados fictícios."""

import copy

from modules.organizations.aggregate import summarize


def _row(member: object, completed: object = False, **extra: object) -> dict[str, object]:
    row: dict[str, object] = {"member": member, "completed": completed}
    row.update(extra)
    return row


def _rows(members: list[str], completed: set[str] | None = None) -> list[dict[str, object]]:
    done = completed or set()
    return [_row(member, member in done) for member in members]


def test_lista_vazia_oculta():
    assert summarize([]) == {"hidden": True}


def test_menos_de_cinco_membros_oculta_exatamente():
    result = summarize(_rows(["a-01", "b-02", "c-03", "d-04"], {"a-01", "b-02"}))
    assert result == {"hidden": True}
    assert set(result) == {"hidden"}


def test_cinco_membros_limite_visivel():
    result = summarize(_rows(["a-01", "b-02", "c-03", "d-04", "e-05"], {"a-01", "c-03"}))
    assert result == {"hidden": False, "total": 5, "completed": 2, "percent": 40.0}
    assert isinstance(result["total"], int)
    assert isinstance(result["completed"], int)
    assert isinstance(result["percent"], float)


def test_conta_membros_distintos_nao_linhas():
    rows = [
        *_rows(["a-01", "b-02", "c-03", "d-04"]),
        _row("a-01"),
        _row("b-02"),
        _row("c-03"),
    ]
    assert summarize(rows) == {"hidden": True}
    rows.append(_row("e-05"))
    assert summarize(rows) == {
        "hidden": False,
        "total": 5,
        "completed": 0,
        "percent": 0.0,
    }


def test_duplicacao_qualquer_true_estrito_conclui():
    rows = [
        _row("a-01", False),
        _row("a-01", True),
        _row("a-01", False),
        _row("b-02", False),
        _row("b-02", "True"),
        _row("c-03", 1),
        _row("d-04", None),
        _row("e-05", True),
    ]
    result = summarize(rows)
    assert result == {"hidden": False, "total": 5, "completed": 2, "percent": 40.0}


def test_completed_strict_exige_true_bool():
    rows = [
        _row("a-01", 1),
        _row("b-02", "true"),
        _row("c-03", [True]),
        _row("d-04", None),
        _row("e-05", True),
    ]
    assert summarize(rows) == {"hidden": False, "total": 5, "completed": 1, "percent": 20.0}


def test_descarta_members_invalidos_ou_ausentes():
    rows = [
        _row(None, True),
        _row("", True),
        _row("   ", True),
        _row(123, True),
        _row(["a-01"], True),
        _row(True, True),
        {"completed": True},
        {"member": "a-01", "completed": True},
        _row("b-02"),
        _row("c-03"),
        _row("d-04"),
        _row("e-05"),
        "linha inválida",
        None,
        42,
    ]
    assert summarize(rows) == {"hidden": False, "total": 5, "completed": 1, "percent": 20.0}


def test_arredonda_para_uma_casa():
    rows = _rows(["a", "b", "c", "d", "e", "f"], {"a", "b", "c", "d", "e"})
    result = summarize(rows)
    assert result["total"] == 6
    assert result["completed"] == 5
    assert result["percent"] == 83.3
    assert isinstance(result["percent"], float)

    rows7 = _rows(["a", "b", "c", "d", "e", "f", "g"], {"a", "b", "c", "d", "e", "f"})
    result7 = summarize(rows7)
    assert result7["percent"] == 85.7


def test_privacidade_sem_membros_campos_extras_ou_metadados():
    rows = [
        _row("aluno-ficticio-01", True, email="a@example.test", real_name="Pessoa A"),
        _row("aluno-ficticio-02", False, email="b@example.test", org_id="org-secreta"),
        _row("aluno-ficticio-03", True, cpf="000.000.000-00"),
        {**_row("aluno-ficticio-04", False), "token": "segredo"},
        _row("aluno-ficticio-05", True, private={"nota": 9}),
    ]
    snapshot = copy.deepcopy(rows)
    result = summarize(rows)

    assert result == {"hidden": False, "total": 5, "completed": 3, "percent": 60.0}
    assert set(result) == {"hidden", "total", "completed", "percent"}
    serialized = repr(result)
    for secret in (
        "aluno-ficticio",
        "example.test",
        "Pessoa A",
        "org-secreta",
        "000.000.000-00",
        "segredo",
        "nota",
    ):
        assert secret not in serialized
    assert rows == snapshot


def test_oculto_nao_vaza_membros_nem_contagem():
    rows = [
        _row("aluno-ficticio-01", True, email="a@example.test"),
        _row("aluno-ficticio-02", True, email="b@example.test"),
        _row("aluno-ficticio-03", False),
        _row("aluno-ficticio-04", True),
    ]
    result = summarize(rows)
    assert result == {"hidden": True}
    assert "aluno-ficticio" not in repr(result)
    assert "total" not in result
