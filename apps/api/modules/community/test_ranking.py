"""Testes unitários do leaderboard público com dados fictícios."""

import copy

from modules.community.ranking import leaderboard


def _row(alias: str, points: int, **overrides: object) -> dict[str, object]:
    row: dict[str, object] = {
        "alias": alias,
        "points": points,
        "ranked": True,
        "active": True,
        "blocked": False,
        "user_id": 9000,
        "real_name": "Pessoa Fictícia",
    }
    row.update(overrides)
    return row


def test_lista_vazia():
    assert leaderboard([]) == []


def test_ordena_por_pontos_e_desempata_por_alias():
    rows = [
        _row("lobo-07", 40),
        _row("coruja-02", 90),
        _row("raposa-03", 70),
        _row("falcao-01", 70),
    ]

    assert leaderboard(rows) == [
        {"alias": "coruja-02", "points": 90, "rank": 1},
        {"alias": "falcao-01", "points": 70, "rank": 2},
        {"alias": "raposa-03", "points": 70, "rank": 2},
        {"alias": "lobo-07", "points": 40, "rank": 4},
    ]


def test_empates_recebem_mesma_posicao_e_pulam_a_seguinte():
    rows = [
        _row("tucano-04", 80),
        _row("coruja-02", 100),
        _row("lobo-07", 100),
        _row("raposa-03", 80),
        _row("falcao-01", 80),
        _row("onca-05", 50),
    ]

    assert leaderboard(rows) == [
        {"alias": "coruja-02", "points": 100, "rank": 1},
        {"alias": "lobo-07", "points": 100, "rank": 1},
        {"alias": "falcao-01", "points": 80, "rank": 3},
        {"alias": "raposa-03", "points": 80, "rank": 3},
        {"alias": "tucano-04", "points": 80, "rank": 3},
        {"alias": "onca-05", "points": 50, "rank": 6},
    ]


def test_pontuacao_zero_e_valida():
    assert leaderboard([_row("coruja-02", 0)]) == [{"alias": "coruja-02", "points": 0, "rank": 1}]


def test_exige_ranked_active_true_e_blocked_false_estritos():
    rows = [
        _row("valido-01", 50),
        _row("nao-rank-02", 100, ranked=False),
        _row("rank-verdadeiro-03", 100, ranked=1),
        _row("rank-texto-04", 100, ranked="true"),
        _row("inativo-05", 100, active=False),
        _row("ativo-verdadeiro-06", 100, active=1),
        _row("ativo-nenhum-07", 100, active=None),
        _row("bloqueado-08", 100, blocked=True),
        _row("bloqueado-zero-09", 100, blocked=0),
        _row("bloqueado-vazio-10", 100, blocked=""),
    ]

    assert leaderboard(rows) == [{"alias": "valido-01", "points": 50, "rank": 1}]


def test_falha_fechado_quando_campo_obrigatorio_falta():
    sem_ranked = _row("sem-rank-01", 90)
    del sem_ranked["ranked"]
    sem_active = _row("sem-active-02", 90)
    del sem_active["active"]
    sem_blocked = _row("sem-blocked-03", 90)
    del sem_blocked["blocked"]
    sem_alias = _row("sem-alias-04", 90)
    del sem_alias["alias"]
    sem_points = _row("sem-pontos-05", 90)
    del sem_points["points"]

    rows: list[dict[str, object]] = [
        _row("elegivel-06", 10),
        sem_ranked,
        sem_active,
        sem_blocked,
        sem_alias,
        sem_points,
        {"ranked": True, "active": True, "blocked": False},
    ]

    assert leaderboard(rows) == [{"alias": "elegivel-06", "points": 10, "rank": 1}]


def test_descarta_alias_e_pontos_invalidos():
    rows = [
        _row("valido-01", 10),
        _row("", 100),
        _row("negativo-02", -1),
        _row("booleano-03", True),
        _row("decimal-04", 10.5),
        _row("texto-05", "100"),
        {"alias": "sem-pontos-06", "ranked": True, "active": True, "blocked": False},
    ]

    assert leaderboard(rows) == [{"alias": "valido-01", "points": 10, "rank": 1}]


def test_resultado_contem_apenas_alias_pontos_e_posicao():
    rows = [
        _row(
            "coruja-02",
            70,
            email="coruja@example.test",
            student_id=123,
            class_id=456,
            season_id="2026-1",
        )
    ]

    result = leaderboard(rows)

    assert result == [{"alias": "coruja-02", "points": 70, "rank": 1}]
    assert list(result[0]) == ["alias", "points", "rank"]


def test_nao_altera_entrada_nem_compartilha_dicionarios():
    rows = [
        _row("raposa-03", 70, real_name="Pessoa Fictícia B"),
        _row("coruja-02", 70, real_name="Pessoa Fictícia A"),
        _row("inativo-04", 100, active=False),
    ]
    original = copy.deepcopy(rows)

    result = leaderboard(rows)

    assert rows == original
    assert len(result) == 2
    assert all(item is not row for item in result for row in rows)
    assert all(set(item) == {"alias", "points", "rank"} for item in result)


def test_perfis_inelegiveis_nao_ocupam_posicoes():
    rows = [
        _row("bloqueado-01", 100, blocked=True),
        _row("inativo-02", 90, active=False),
        _row("coruja-03", 80),
    ]

    assert leaderboard(rows) == [{"alias": "coruja-03", "points": 80, "rank": 1}]
