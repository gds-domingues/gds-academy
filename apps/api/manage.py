#!/usr/bin/env python
"""Entrada de administração do Django."""

from __future__ import annotations

import os
import sys


def main() -> None:
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:  # pragma: no cover - depende do ambiente
        raise ImportError(
            "Django não está instalado. Rode `uv sync --frozen` em apps/api."
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
