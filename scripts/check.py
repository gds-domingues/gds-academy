#!/usr/bin/env python
"""Verificações locais reproduzíveis do piloto."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API_DIR = ROOT / "apps" / "api"
WEB_DIR = ROOT / "apps" / "web"


def _resolve_tool(name: str) -> str:
    found = shutil.which(name)
    if not found:
        raise RuntimeError(
            f"Ferramenta '{name}' não encontrada no PATH. "
            + (
                "Instale uv (https://docs.astral.sh/uv/) para testar a API."
                if name == "uv"
                else "Instale pnpm 12.31.0 para testar o cliente web."
            )
        )
    return found


def _run(step: str, command: Sequence[str], cwd: Path, env: dict[str, str] | None = None) -> bool:
    print(f"[check:{step}] {' '.join(command)}", flush=True)
    completed = subprocess.run(
        list(command),
        cwd=cwd,
        env=env,
        check=False,
    )
    if completed.returncode != 0:
        print(f"[check:{step}] FALHOU (código {completed.returncode})", file=sys.stderr)
        return False
    return True


def check_api() -> bool:
    try:
        uv = _resolve_tool("uv")
    except RuntimeError as exc:
        print(f"[check:api] {exc}", file=sys.stderr)
        return False

    steps: list[tuple[list[str], Path, dict[str, str] | None]] = [
        ([uv, "sync", "--frozen", "--all-groups"], API_DIR, None),
        ([uv, "run", "--frozen", "ruff", "check", "."], API_DIR, None),
        ([uv, "run", "--frozen", "ruff", "format", "--check", "."], API_DIR, None),
        ([uv, "run", "--frozen", "mypy"], API_DIR, None),
        ([uv, "run", "--frozen", "python", "manage.py", "check"], API_DIR, None),
        (
            [uv, "run", "--frozen", "python", "manage.py", "makemigrations", "--check", "--dry-run"],
            API_DIR,
            None,
        ),
        ([uv, "run", "--frozen", "pytest"], API_DIR, None),
    ]
    for command, cwd, env in steps:
        if not _run("api", command, cwd, env):
            return False
    return True


def check_web() -> bool:
    try:
        pnpm = _resolve_tool("pnpm")
    except RuntimeError as exc:
        print(f"[check:web] {exc}", file=sys.stderr)
        return False

    env = os.environ.copy()
    env.setdefault("NEXT_TELEMETRY_DISABLED", "1")
    steps = [
        [pnpm, "install", "--frozen-lockfile"],
        [pnpm, "lint"],
        [pnpm, "typecheck"],
        [pnpm, "test"],
        [pnpm, "build"],
    ]
    for command in steps:
        if not _run("web", command, WEB_DIR, env):
            return False
    return True


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Executa verificações locais. A API usa SQLite por padrão; o Compose usa PostgreSQL. "
            "Falhas retornam código diferente de zero."
        )
    )
    parser.add_argument(
        "target",
        nargs="?",
        choices=("api", "web", "e2e", "all"),
        default="all",
        help="Conjunto a verificar (padrão: all).",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    results: list[bool] = []
    if args.target in {"api", "all"}:
        results.append(check_api())
    if args.target in {"web", "all"}:
        results.append(check_web())

    if args.target in {"e2e", "all"}:
        results.append(_run("e2e", [_resolve_tool("node"), "tests/contracts/study.cjs"], ROOT))

    ok = all(results)
    print(f"[check] resultado: {'OK' if ok else 'FALHA'}", flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
