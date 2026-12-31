"""Auditoria independente do lote sintético. Não lê arquivos de produção."""

import json
import unicodedata
from collections import Counter
from pathlib import Path
from statistics import mean
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[2]
MATRIX = dict(easy=6, medium=14, hard=12, advanced=6, challenge=2)


def packaged(module, name):
    data = (ROOT / "apps/api/modules" / module / "data" / name).read_bytes()
    assert data == (ROOT / "fixtures/demo" / module / name).read_bytes(), name
    return data.decode("utf-8")


def normalized(value):
    return "".join(
        c for c in unicodedata.normalize("NFKD", value.casefold()) if c.isalnum()
    )


def audit():
    content = json.loads(packaged("content", "demo_seguranca_mais.json"))
    guide, illustration = content["assets"]
    assert guide["source_text"].count("## Ficha ") == len(guide["pages"]) == 24
    figure = ElementTree.fromstring(illustration["source_text"])
    assert figure.tag == "{http://www.w3.org/2000/svg}svg"
    assert all(
        node.tag.split("}")[-1]
        in {"svg", "g", "rect", "text", "title", "desc", "tspan", "path"}
        for node in figure.iter()
    )
    assert len(content["lessons"]) == 6
    stems, ids = set(), set()
    texts, reasons = set(), set()
    failures = []
    for chapter, letter in enumerate("ab", 1):
        data = packaged("questions", f"demo_seguranca_mais_{letter}.jsonl")
        rows = [json.loads(line) for line in data.splitlines() if line.strip()]
        assert Counter(row["difficulty"] for row in rows) == MATRIX
        assert sorted(Counter(row["objective_id"] for row in rows).values()) == [
            13,
            13,
            14,
        ]
        ranks = []
        for row in rows:
            key = row["external_id"]
            stem = normalized(row["stem"])
            assert key and key not in ids and stem and stem not in stems, key
            ids.add(key)
            stems.add(stem)
            assert row["status"] == "draft" and row["edition_id"] == "demo-v1", key
            assert (
                row["chapter_id"] == f"demo-c{chapter:02}"
                and row["language"] == "pt-BR"
            ), key
            source = row["source"]
            page = guide["pages"][source["page_index"] - 1]
            assert (
                source["asset_id"] == guide["external_id"]
                and source["rights"] == "original"
            ), key
            assert (
                page["chapter_position"] == chapter
                and page["section"] == source["section"]
            ), key
            assert page["printed_label"] == source["page_label"], key
            options = row["options"]
            for option in options:
                for field, seen in (("text", texts), ("rationale", reasons)):
                    value = option[field].strip()
                    assert not any(
                        mark in value for mark in ("?", "�", "Ã£", "Ã§", "Ã©")
                    ), (key, field)
                    assert normalized(value) not in seen, (key, field)
                    seen.add(normalized(value))
            assert sorted(o["score"] for o in options) == [0, 20, 50, 75, 100], key
            assert (
                len({o["id"] for o in options})
                == len({normalized(o["text"]) for o in options})
                == 5
            ), key
            assert all(o["rationale"].strip() and o["text"].strip() for o in options), (
                key
            )
            ranks.append(
                [
                    o["score"]
                    for o in sorted(options, key=lambda o: -len(o["text"].strip()))
                ]
            )
        longest = sum(scores[0] == 100 for scores in ranks)
        best = max(map(mean, zip(*ranks, strict=True)))
        by_position = max(
            mean(row["options"][index]["score"] for row in rows) for index in range(5)
        )
        print(
            f"{letter.upper()} | 40 famílias | mais longa ideal em {longest}/40 | "
            f"melhor média por extensão {best:.2f}% | posição fixa {by_position:.2f}%"
        )
        if longest > 14 or max(best, by_position) > 70:
            failures.append(letter.upper())
    if failures:
        raise SystemExit(
            "Revisar pistas de extensão nos capítulos " + ", ".join(failures)
        )


if __name__ == "__main__":
    audit()
