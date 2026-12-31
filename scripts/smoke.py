#!/usr/bin/env python
"""Smoke test básico pela única origem publicada (proxy Caddy)."""

from __future__ import annotations

import argparse
import json
import sys
import urllib.error
import urllib.request
from dataclasses import dataclass
from urllib.parse import urljoin

DEFAULT_URL = "http://127.0.0.1:8080"


@dataclass(frozen=True)
class Endpoint:
    path: str
    expected_status: int = 200
    json_check: str | None = None


ENDPOINTS: tuple[Endpoint, ...] = (
    Endpoint("/healthz", 200, "web"),
    Endpoint("/api/v1/health/live", 200, "live"),
    Endpoint("/api/v1/health/ready", 200, "ready"),
)


def _check_json(path: str, payload: object) -> bool:
    if not isinstance(payload, dict):
        return False
    if path == "/healthz":
        return payload.get("status") == "ok" and payload.get("service") == "web"
    if path == "/api/v1/health/live":
        return payload.get("status") == "ok" and payload.get("service") == "api"
    if path == "/api/v1/health/ready":
        checks = payload.get("checks")
        return payload.get("status") == "ok" and isinstance(checks, dict) and checks.get(
            "database"
        ) == "ok"
    return True


def run_smoke(base_url: str, timeout: float = 5.0) -> list[str]:
    errors: list[str] = []
    base = base_url.rstrip("/") + "/"
    for endpoint in ENDPOINTS:
        url = urljoin(base, endpoint.path.lstrip("/"))
        request = urllib.request.Request(url, headers={"Accept": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                body = response.read().decode("utf-8", errors="replace")
                status = response.status
                content_type = response.headers.get("Content-Type", "")
        except urllib.error.HTTPError as exc:
            errors.append(f"{endpoint.path}: HTTP {exc.code}, esperado {endpoint.expected_status}")
            continue
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            errors.append(f"{endpoint.path}: falha de conexão ({exc.__class__.__name__})")
            continue

        if status != endpoint.expected_status:
            errors.append(f"{endpoint.path}: HTTP {status}, esperado {endpoint.expected_status}")
            continue
        if "application/json" not in content_type:
            errors.append(f"{endpoint.path}: Content-Type inesperado")
            continue
        try:
            payload = json.loads(body)
        except json.JSONDecodeError:
            errors.append(f"{endpoint.path}: JSON inválido")
            continue
        if not _check_json(endpoint.path, payload):
            errors.append(f"{endpoint.path}: resposta JSON fora do contrato")
        else:
            print(f"OK {endpoint.path} HTTP {status}")
    return errors


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Verifica saúde de web e API pela URL do proxy.")
    parser.add_argument("--url", default=DEFAULT_URL, help=f"URL base (padrão: {DEFAULT_URL}).")
    parser.add_argument("--timeout", type=float, default=5.0, help="Timeout por requisição em segundos.")
    args = parser.parse_args(argv)

    errors = run_smoke(args.url, timeout=args.timeout)
    if errors:
        for error in errors:
            print(f"FALHA {error}", file=sys.stderr)
        return 1
    print("Smoke concluído com sucesso.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
