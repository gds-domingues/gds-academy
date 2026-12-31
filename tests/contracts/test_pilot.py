"""Oráculos independentes para as respostas da aplicação e exemplos de T00."""

import json
from collections import Counter
from copy import deepcopy
from pathlib import Path
from unittest import TestCase
from uuid import UUID, uuid4

ROOT = Path(__file__).parents[2]
VECTORS = json.loads((ROOT / "ops/vectors.json").read_text(encoding="utf8"))
PUBLIC, PRIVATE = [
    json.loads(block.split("```")[0])
    for block in (ROOT / "contracts/pilot.md")
    .read_text(encoding="utf8")
    .split("```json")[1:]
]


def validate_item(item):
    if set(item) != {
        "slot",
        "revision",
        "stem",
        "options",
        "selected",
        "confidence",
        "flagged",
    }:
        raise ValueError("campos de posição")
    if not (type(item["slot"]) is int and 1 <= item["slot"] <= 20):
        raise ValueError("posição inválida")
    options = item["options"]
    if len(options) != 5 or any(set(o) != {"id", "text"} for o in options):
        raise ValueError("alternativas com campos indevidos")
    ids = {o["id"] for o in options}
    if len(ids) != 5 or len({o["text"].strip().casefold() for o in options}) != 5:
        raise ValueError("alternativa duplicada")
    if item["selected"] is not None and item["selected"] not in ids:
        raise ValueError("seleção alheia")


def validate_attempt(items):
    if len(items) != 20 or {item["slot"] for item in items} != set(range(1, 21)):
        raise ValueError("índice incompleto")
    for item in items:
        validate_item(item)
    if len({o["id"] for item in items for o in item["options"]}) != 100:
        raise ValueError("tokens de opção reutilizados")


def demo_rows(chapter):
    if chapter not in ("a", "b"):
        raise ValueError("capítulo de demonstração inválido")
    path = ROOT / "fixtures/demo/questions" / f"demo_seguranca_mais_{chapter}.jsonl"
    return [json.loads(line) for line in path.read_text(encoding="utf8").splitlines()]


def validate_open_demo(payload, chapter="a", previous_tokens=()):
    """Confere o JSON recebido usando apenas o lote público de desenvolvimento."""
    rows = demo_rows(chapter)
    known = {row["stem"]: row for row in rows}
    hidden = {row["explanation"] for row in rows}
    hidden.update(option["rationale"] for row in rows for option in row["options"])
    hidden.update(row["external_id"] for row in rows)
    forbidden = {
        "score",
        "credits",
        "ideal",
        "correct",
        "answer_key",
        "rationale",
        "reason",
        "explanation",
        "family",
        "family_id",
        "version_id",
        "weight",
        "source",
        "canonical_order",
        "seed",
        "earned",
        "passed",
        "is_correct",
        "solution",
    }

    def check_nested(value):
        if isinstance(value, dict):
            if forbidden.intersection(key.casefold() for key in value):
                raise ValueError("campo privado")
            for child in value.values():
                check_nested(child)
        elif isinstance(value, list):
            for child in value:
                check_nested(child)
        elif isinstance(value, str) and any(secret in value for secret in hidden):
            raise ValueError("conteúdo privado")

    check_nested(payload)
    UUID(payload["id"])
    items = payload["items"]
    validate_attempt(items)
    families = set()
    tokens = set()
    counts = Counter()
    for item in items:
        row = known.get(item["stem"])
        if row is None or row["external_id"] in families:
            raise ValueError("família alheia ou repetida")
        families.add(row["external_id"])
        counts[row["difficulty"]] += 1
        if type(item["revision"]) is not int or item["revision"] < 0:
            raise ValueError("revisão inválida")
        if type(item["flagged"]) is not bool:
            raise ValueError("marcação inválida")
        canonical = {option["id"] for option in row["options"]}
        if {o["text"] for o in item["options"]} != {o["text"] for o in row["options"]}:
            raise ValueError("alternativas de outra família")
        for option in item["options"]:
            token = option["id"]
            if not isinstance(token, str) or not token.strip() or token in canonical:
                raise ValueError("identificador canônico")
            tokens.add(token)
    if tokens.intersection(previous_tokens):
        raise ValueError("token de outra tentativa")
    if counts != {"easy": 3, "medium": 7, "hard": 6, "advanced": 3, "challenge": 1}:
        raise ValueError("matriz incorreta para banco completo")
    return tokens


def responses_for(case):
    return [
        score
        for score, count in zip(VECTORS["credits"], case["counts"], strict=True)
        for _ in range(count)
    ] + [None] * case.get("unanswered", 0)


class PilotContractTest(TestCase):
    def test_demo_oracle(self):
        items = []
        for slot, row in enumerate(demo_rows("a")[::2], 1):
            options = [{"id": str(uuid4()), "text": o["text"]} for o in row["options"]]
            items.append(dict(PUBLIC, slot=slot, stem=row["stem"], options=options))
        attempt = {"id": str(uuid4()), "status": "active", "items": items}
        tokens = validate_open_demo(attempt)
        self.assertEqual(len(tokens), 100)
        with self.assertRaisesRegex(ValueError, "outra tentativa"):
            validate_open_demo(attempt, previous_tokens=tokens)
        with self.assertRaisesRegex(ValueError, "alheia"):
            validate_open_demo(attempt, chapter="b")
        for leak in (
            {"result": [{"weight": 100}]},
            {"message": demo_rows("a")[0]["explanation"]},
        ):
            with self.assertRaisesRegex(ValueError, "privado"):
                validate_open_demo({**attempt, "metadata": leak})
        altered = deepcopy(attempt)
        altered["items"][0]["options"][0]["id"] = "a"
        with self.assertRaisesRegex(ValueError, "canônico"):
            validate_open_demo(altered)
        altered = deepcopy(attempt)
        altered["items"][0]["options"][0]["text"] = "Alternativa substituída"
        with self.assertRaisesRegex(ValueError, "outra família"):
            validate_open_demo(altered)

    def test_example(self):
        validate_item(PUBLIC)
        self.assertEqual(set(PRIVATE["credits"]), {o["id"] for o in PUBLIC["options"]})
        self.assertEqual(
            sorted(PRIVATE["credits"].values(), reverse=True), VECTORS["credits"]
        )

    def test_detect_leak(self):
        for field in ["score", "reason", "correct", "source", "family_id"]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_item({**PUBLIC, field: None})
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_item(
                    {
                        **PUBLIC,
                        "options": [{**o, field: None} for o in PUBLIC["options"]],
                    }
                )

    def test_detect_reuse(self):
        items = [dict(PUBLIC, slot=i) for i in range(1, 21)]
        with self.assertRaisesRegex(ValueError, "reutilizados"):
            validate_attempt(items)
        for item in items:
            item["options"] = [
                dict(o, id=f"{item['slot']}-{o['id']}") for o in item["options"]
            ]
        validate_attempt(items)
        with self.assertRaisesRegex(ValueError, "incompleto"):
            validate_attempt(items[1:])

    def test_fixture_vectors(self):
        for case in VECTORS["cases"]:
            with self.subTest(case=case["id"]):
                values = responses_for(case)
                self.assertEqual(len(values), 20)
                total = sum(v or 0 for v in values)
                self.assertEqual(total, case["earned"])
                self.assertEqual(total / 20, case["percent"])
                self.assertEqual(total > 1600, case["passed"])
                self.assertEqual(values.count(100), case["ideal"])
