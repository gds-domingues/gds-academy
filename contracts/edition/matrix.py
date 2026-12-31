"""Contrato verificável do Studio. Nenhum conteúdo privado é impresso."""

from collections import Counter, defaultdict
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def quota(n):
    if type(n) is not int or n < 1:
        raise ValueError("Confirme pelo menos um capítulo avaliável.")
    return max(40, (10001 + n - 1) // n)


def coverage(form, families):
    """Recebe uma linha por versão corrente, já consolidada por família editorial."""
    rights = form["authorization"]
    if not (
        form["origin"] == "production"
        and form["state"] == "confirmed"
        and all(
            form.get(k)
            for k in (
                "confirmed_by",
                "confirmed_at",
                "edition_id",
                "title",
                "language",
                "exam_version",
                "source_inventory",
                "domains",
            )
        )
        and rights["reference"]
        and rights["confirmed_by"]
        and all(rights[k] is True for k in ("process", "adapt", "display"))
    ):
        return {"state": "pending", "n": None, "k": None, "published": 0}
    chapters = [c for c in form["chapters"] if c["assessable"] is True]
    k = quota(len(chapters))
    goals = {c["id"]: set(c["objectives"]) for c in chapters}
    if len(goals) != len(chapters) or any(not g for g in goals.values()):
        raise ValueError("Capítulos repetidos ou sem objetivos.")
    counts = {key: Counter() for key in goals}
    ids, duplicates = {}, set()
    for f in families:
        if not (
            f["origin"] == "production"
            and f["edition_id"] == form["edition_id"]
            and f["current"] is True
            and f["authorized"] is True
            and f["reference_checked"] is True
            and f["state"] in {"approved", "published"}
            and f["reviewer"]
            and f["author"]
            and f["reviewer"] != f["author"]
            and f["family"]
            and f["objective"] in goals.get(f["chapter"], set())
        ):
            continue
        key = f["family"]
        if key in ids:
            if (
                ids[key]["chapter"] != f["chapter"]
                or ids[key]["objective"] != f["objective"]
            ):
                duplicates.add(key)
            elif f["state"] == "published":
                ids[key] = f
        else:
            ids[key] = f
    for key, f in ids.items():
        if key not in duplicates:
            counts[f["chapter"]][f["state"]] += 1
    rows = {}
    for chapter, c in counts.items():
        rows[chapter] = {
            "published": c["published"],
            "reserve": c["approved"],
            "missing": max(0, k - c["published"]),
            "excess": max(0, c["published"] - k),
        }
    ok = not duplicates and all(r["published"] == k for r in rows.values())
    return {
        "state": "balanced" if ok else "incomplete",
        "n": len(rows),
        "k": k,
        "target": len(rows) * k,
        "published": sum(r["published"] for r in rows.values()),
        "conflicts": len(duplicates),
        "chapters": rows,
    }


def demo():
    base = HERE.parents[1] / "fixtures" / "demo"
    lessons = json.loads(
        (base / "content" / "demo_seguranca_mais.json").read_text(encoding="utf8")
    )["lessons"]
    anchors = {s["title"]: (l, s["anchor"]) for l in lessons for s in l["sections"]}
    matrix = defaultdict(dict)
    seen = set()
    for file in sorted((base / "questions").glob("*.jsonl")):
        for line in file.read_text(encoding="utf8").splitlines():
            item = json.loads(line)
            source = item["source"]
            lesson, anchor = anchors[source["section"]]
            ch = lesson["chapter_position"]
            objective = "DEMO-" + ("A" if ch == 1 else "B") + str(lesson["position"])
            if (
                item["external_id"] in seen
                or item["edition_id"] != "demo-v1"
                or item["objective_id"] != objective
                or item["chapter_id"] != f"demo-c{ch:02}"
                or source["kind"] != "synthetic"
                or source["asset_id"] != "demo-guia-seguranca-mais"
                or not 1 <= source["page_index"] <= 24
            ):
                raise ValueError("Referência incompatível na demonstração.")
            seen.add(item["external_id"])
            row = matrix[item["chapter_id"]].setdefault(
                objective,
                {
                    "outcome": lesson["title"],
                    "lesson": lesson["slug"],
                    "references": [],
                    "families": 0,
                },
            )
            row["families"] += 1
            ref = {
                k: source[k]
                for k in ("asset_id", "page_index", "page_label", "section")
            }
            ref["anchor"] = anchor
            if ref not in row["references"]:
                row["references"].append(ref)
    return {
        "origin": "demo",
        "edition_id": "demo-v1",
        "eligible_for_real_coverage": False,
        "domains": {
            "demo-c01": "Identidade e acesso",
            "demo-c02": "Resposta a incidentes",
        },
        "chapters": dict(matrix),
    }


if __name__ == "__main__":
    print(
        json.dumps(
            coverage(
                json.loads((HERE / "editorial.json").read_text(encoding="utf8")), []
            )
        )
    )
    print("Exemplo sintético", len(demo()["chapters"]), "capítulos.")
