import copy

from modules.tutor.retrieval import rank

SECTIONS = [
    {
        "id": "s1",
        "title": "Introdução à Python",
        "body": "Python é uma linguagem de programação versátil.",
        "metadados": {"categoria": "introducao"},
    },
    {
        "id": "s2",
        "title": "Curso Avançado em Tutoria",
        "body": "Aprenda a criar tutores interativos.",
        "metadados": {"categoria": "avancado"},
    },
    {
        "id": "s3",
        "title": "Revisão Básica de Termos",
        "body": "Termos importantes para iniciantes.",
        "metadados": {"categoria": "basico"},
    },
]


def test_rank_basic_matches_only_relevant():
    result = rank("Python", SECTIONS)
    assert [r["id"] for r in result] == ["s1"]


def test_rank_no_evidence():
    assert rank("xyz", SECTIONS) == []


def test_rank_only_stopwords():
    assert rank("o de a the and", SECTIONS) == []


def test_rank_limit():
    result = rank("termos", SECTIONS, limit=1)
    assert len(result) == 1
    assert result[0]["id"] == "s3"


def test_rank_limit_non_positive():
    assert rank("python", SECTIONS, limit=0) == []
    assert rank("python", SECTIONS, limit=-2) == []


def test_case_and_accents_ignored():
    result = rank("INTRODUCAO", SECTIONS)
    assert [r["id"] for r in result] == ["s1"]


def test_no_mutation_and_original_objects():
    original = copy.deepcopy(SECTIONS)
    result = rank("python", SECTIONS)
    assert original == SECTIONS
    assert result[0] is SECTIONS[0]


def test_no_duplicated_ids():
    sections = [
        {"id": "dup", "title": "Python", "body": "Python", "metadados": {}},
        {"id": "dup", "title": "Python", "body": "Python", "metadados": {}},
        {"id": "other", "title": "Outros", "body": "Outros", "metadados": {}},
    ]
    result = rank("python", sections)
    assert [r["id"] for r in result] == ["dup"]
