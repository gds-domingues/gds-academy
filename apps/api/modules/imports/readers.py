"""Adaptadores locais para rascunhos. Erros públicos não incluem o registro."""

import csv
import io
import json
import os
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

from modules.content.models import AssetKind
from modules.questions.models import Difficulty
from modules.questions.validation import (
    collect_rubric_errors,
    collect_source_payload_errors,
    content_fingerprint,
)

from .documents import markdown, safe_path

KINDS = {
    ".md": AssetKind.OBSIDIAN,
    ".markdown": AssetKind.MARKDOWN,
    ".pdf": AssetKind.PDF,
    ".png": AssetKind.IMAGE,
    ".jpg": AssetKind.IMAGE,
    ".jpeg": AssetKind.IMAGE,
    ".webp": AssetKind.IMAGE,
    ".csv": AssetKind.CSV,
    ".jsonl": AssetKind.JSONL,
    ".sqlite": AssetKind.DATABASE,
    ".sqlite3": AssetKind.DATABASE,
    ".db": AssetKind.DATABASE,
}
LIMIT = 64 * 1024**2


def kind(path, data):
    ext = Path(safe_path(path)).suffix.lower()
    if ext not in KINDS or not 0 < len(data) <= LIMIT:
        raise ValueError("invalid_source")
    return KINDS[ext]


def read_database(data):
    if not data.startswith(b"SQLite format 3\x00"):
        raise ValueError("invalid_database")
    with closing(sqlite3.connect(":memory:")) as db:
        db.deserialize(data)
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA query_only=ON")
        db.setlimit(sqlite3.SQLITE_LIMIT_LENGTH, 1024 * 1024)
        db.setlimit(sqlite3.SQLITE_LIMIT_COLUMN, 80)
        db.set_progress_handler(lambda: 1, 10000000)
        db.row_factory = sqlite3.Row
        if not any(
            r["name"] == "questions" and r["type"] == "table"
            for r in db.execute("PRAGMA table_list")
        ):
            raise ValueError("missing_table")
        for row in db.execute("SELECT * FROM questions LIMIT 50001"):
            yield dict(row)


def parse_json(text):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("duplicate_field")
        return result

    return json.loads(text, object_pairs_hook=unique)


def question(raw, tabular):
    try:
        row = parse_json(raw) if isinstance(raw, str) else dict(raw)
        if not isinstance(row, dict) or None in row:
            raise ValueError
        if tabular:
            for key in ("options", "source", "tags", "schema_version", "version"):
                row[key] = parse_json(row[key])
            row["source"].setdefault("record_id", row["external_id"])
        required = (
            "language",
            "external_id",
            "edition_id",
            "chapter_id",
            "objective_id",
            "stem",
            "explanation",
        )
        if (
            not all(isinstance(row[k], str) and row[k].strip() for k in required)
            or type(row["version"]) is not int
            or row["version"] < 1
            or type(row["schema_version"]) is not int
            or row["schema_version"] != 1
            or row["difficulty"] not in Difficulty.values
            or not isinstance(row["tags"], list)
            or not all(isinstance(t, str) for t in row["tags"])
            or not isinstance(row["options"], list)
            or collect_rubric_errors(row["options"])
            or collect_source_payload_errors(row["source"])
        ):
            raise ValueError
        clean = {
            k: row[k]
            for k in (
                *required,
                "tags",
                "source",
                "schema_version",
                "version",
                "difficulty",
                "options",
            )
        }
        encoded = json.dumps(clean, ensure_ascii=False, allow_nan=False)
        if len(encoded.encode()) > 200000 or "\\u0000" in encoded:
            raise ValueError
        return dict(
            kind="question",
            data={**clean, "status": "draft"},
            fingerprint=content_fingerprint(
                row["stem"], [option["text"] for option in row["options"]]
            ),
        )
    except (TypeError, ValueError, KeyError, AttributeError, RecursionError, OverflowError):
        return {"error": "invalid_question"}


def rows(path, data):
    source = kind(path, data)
    ext = Path(path).suffix.lower()
    if source in (AssetKind.PDF, AssetKind.IMAGE):
        result = subprocess.run(  # noqa: S603 - binário local fixo, documento via stdin
            [sys.executable, "-I", str(Path(__file__).with_name("documents.py")), ext],
            input=data,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=240,
            env={
                k: os.environ[k]
                for k in ("PATH", "SystemRoot", "TEMP", "TMP", "LANG")
                if k in os.environ
            },
        )
        if result.returncode:
            raise ValueError("document_failed")
        for line in result.stdout.splitlines():
            yield json.loads(line)
        return
    if source == AssetKind.DATABASE:
        table = read_database(data)
    else:
        text = data.decode("utf-8-sig")
        if "\x00" in text:
            raise ValueError("binary_text")
        if source in (AssetKind.OBSIDIAN, AssetKind.MARKDOWN):
            yield from markdown(text, path)
            return
        if source == AssetKind.CSV:
            table = csv.DictReader(io.StringIO(text, newline=""), strict=True)
            if not table.fieldnames or len(set(table.fieldnames)) != len(table.fieldnames):
                raise ValueError("duplicate_field")
        else:
            table = text.splitlines()
    for raw in table:
        yield question(raw, source != AssetKind.JSONL)


def preview(path, data):
    seen = set()
    keys = set()
    n = 0
    for n, row in enumerate(rows(path, data), 1):
        if n > 50000:
            raise ValueError("record_limit")
        if row.get("kind") == "question":
            q = row["data"]
            key = (q["external_id"], q["version"])
            if row["fingerprint"] in seen or key in keys:
                row["error"] = "duplicate"
            seen.add(row["fingerprint"])
            keys.add(key)
        yield {"position": n, **row}
    if not n:
        raise ValueError("empty_source")
