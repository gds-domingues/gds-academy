#!/usr/bin/env python
"""Bootstrap local idempotente: .env não sensível e segredos fora do Git.

Não executa Docker, não cria dados de demonstração e nunca sobrescreve segredos.
Use --demo para isolar o projeto Compose (nome terminado em -demo e volumes
próprios). A carga fictícia continua sendo um passo explícito (seed_demo).
"""

from __future__ import annotations

import argparse
import os
import re
import secrets
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ENV_FILE = ROOT / ".env"
DEFAULT_SECRETS_DIR = ROOT / "secrets"
DEFAULT_PROJECT = "gds-academy"
DEFAULT_PORT = 8080

SECRET_FILES = (
    "django_secret_key",
    "db_name",
    "db_user",
    "db_password",
    "redis_password",
)
PASSWORD_FILES = {"django_secret_key", "db_password", "redis_password"}
WEAK_VALUES = {
    "",
    "postgres",
    "password",
    "senha",
    "secret",
    "changeme",
    "change-me",
    "admin",
    "root",
    "gds",
    "gds_academy",
    "redis",
}

BASE_ENV_DEFAULTS: dict[str, str] = {
    "COMPOSE_PROJECT_NAME": DEFAULT_PROJECT,
    "SECRETS_DIR": "./secrets",
    "APP_BIND": "127.0.0.1",
    "APP_PORT": str(DEFAULT_PORT),
    "DJANGO_ENV": "development",
    "DJANGO_DEBUG": "false",
    "DJANGO_LOG_LEVEL": "INFO",
    "DJANGO_ALLOWED_HOSTS": "localhost,127.0.0.1,api",
    "DJANGO_CSRF_TRUSTED_ORIGINS": "http://127.0.0.1:8080,http://localhost:8080",
    "DJANGO_SECURE_SSL_REDIRECT": "false",
    "DJANGO_SECURE_COOKIES": "false",
    "DEMO_MODE": "false",
    "GUNICORN_WORKERS": "3",
    "GUNICORN_TIMEOUT": "30",
    "CELERY_LOG_LEVEL": "INFO",
    "CELERY_WORKER_CONCURRENCY": "2",
}


def _parse_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, value = stripped.split("=", 1)
        key = key.strip()
        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
            values[key] = value.strip()
    return values


def _read_env_example(root: Path) -> dict[str, str]:
    example = root / ".env.example"
    parsed = _parse_env_file(example) if example.is_file() else {}
    merged = dict(BASE_ENV_DEFAULTS)
    merged.update(parsed)
    return merged


def _slug(value: str) -> str:
    candidate = re.sub(r"[^a-z0-9_-]+", "-", value.strip().lower()).strip("-_")
    candidate = re.sub(r"-{2,}", "-", candidate)
    if not candidate:
        raise ValueError("Nome de projeto Compose vazio após normalização.")
    if not candidate[0].isalnum():
        candidate = f"gds-{candidate}"
    return candidate


def _default_project(root: Path) -> str:
    # O diretório principal usa o nome estável do produto; worktrees derivam o nome.
    if root.name.lower() == "bookcourse":
        return DEFAULT_PROJECT
    return f"gds-{_slug(root.name)}"


def _atomic_write(path: Path, content: str, mode: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.tmp-{os.getpid()}")
    fd = os.open(temp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, mode)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(content)
        os.replace(temp, path)
    finally:
        if temp.exists():
            temp.unlink()
    try:
        os.chmod(path, mode)
    except OSError:  # pragma: no cover - sistemas de arquivos sem POSIX
        pass


def _new_secret_value(name: str) -> str:
    if name == "db_name":
        return f"gds_academy_{secrets.token_hex(4)}"
    if name == "db_user":
        return f"gds_api_{secrets.token_hex(3)}"
    if name == "django_secret_key":
        return secrets.token_urlsafe(48)
    return secrets.token_urlsafe(36)


def _ensure_secrets(secrets_dir: Path, root: Path) -> dict[str, str]:
    secrets_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        os.chmod(secrets_dir, 0o700)
    except OSError:  # pragma: no cover
        pass

    # O Compose local monta arquivos individualmente, preservando o UID do host.
    # Só permita leitura por UIDs de contêiner dentro de diretório privado POSIX.
    private_dir = os.name == "posix" and (secrets_dir.stat().st_mode & 0o777) == 0o700
    secret_mode = 0o444 if private_dir else 0o600
    created: list[str] = []
    values: dict[str, str] = {}
    for name in SECRET_FILES:
        path = secrets_dir / name
        if path.is_symlink() or (path.exists() and path.stat().st_nlink != 1):
            raise RuntimeError(f"Arquivo de segredo não pode ser um link: {name}")
        if path.is_file():
            value = path.read_text(encoding="utf-8").strip()
            if value:
                if name in PASSWORD_FILES:
                    minimum = 50 if name == "django_secret_key" else 16
                    if len(value) < minimum or value.lower() in WEAK_VALUES:
                        raise RuntimeError(
                            f"Segredo existente {name} é fraco; bootstrap não sobrescreve. "
                            f"Corrija manualmente em {secrets_dir}."
                        )
                values[name] = value
                try:
                    os.chmod(path, secret_mode)
                except OSError:  # pragma: no cover
                    pass
                continue

        value = _new_secret_value(name)
        if name == "redis_password":
            # Distinto do banco e da chave Django, mesmo em colisão improvável.
            while value in values.values():
                value = _new_secret_value(name)
        encoded = f"{value}\n".encode()
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        try:
            with os.fdopen(fd, "wb") as handle:
                handle.write(encoded)
        finally:
            try:
                os.chmod(path, secret_mode)
            except OSError:  # pragma: no cover
                pass
        values[name] = value
        created.append(name)

    if created:
        print(f"Segredos criados em {secrets_dir}: {', '.join(created)}")
    else:
        print(f"Segredos preservados em {secrets_dir}.")
    return values


def _resolve_secrets_dir(raw: str | None, root: Path) -> Path:
    if raw:
        return Path(raw).expanduser().resolve()
    return DEFAULT_SECRETS_DIR


def _render_env(values: dict[str, str], order: list[str]) -> str:
    lines = [
        "# Gerado por scripts/bootstrap.py. Valores não sensíveis; segredos ficam em SECRETS_DIR.",
        "# Não coloque senhas, chaves ou tokens neste arquivo.",
    ]
    emitted: set[str] = set()
    for key in order:
        if key in values and key not in emitted:
            lines.append(f"{key}={values[key]}")
            emitted.add(key)
    for key in sorted(values):
        if key not in emitted:
            lines.append(f"{key}={values[key]}")
    return "\n".join(lines) + "\n"


def bootstrap(
    *,
    demo: bool = False,
    project_name: str | None = None,
    port: int | None = None,
    secrets_dir: str | None = None,
    env_file: Path | None = None,
    root: Path = ROOT,
) -> Path:
    env_path = (env_file or (root / ".env")).expanduser().resolve()
    existing = _parse_env_file(env_path)
    defaults = _read_env_example(root)
    example_order = list(_parse_env_file(root / ".env.example").keys()) or list(
        BASE_ENV_DEFAULTS
    )

    existing_project = existing.get("COMPOSE_PROJECT_NAME", "").strip()
    base_project_raw = project_name or existing_project or _default_project(root)
    base_project = _slug(base_project_raw)
    if not project_name and base_project.endswith("-demo"):
        base_project = base_project.removesuffix("-demo")
    target_project = f"{base_project}-demo" if demo else base_project

    selected_port = port if port is not None else None
    if selected_port is None:
        raw_port = existing.get("APP_PORT") or defaults.get("APP_PORT") or str(DEFAULT_PORT)
        try:
            selected_port = int(raw_port)
        except ValueError as exc:
            raise ValueError("APP_PORT existente deve ser inteiro.") from exc
    if not (1 <= selected_port <= 65535):
        raise ValueError("APP_PORT deve estar entre 1 e 65535.")

    values = dict(defaults)
    values.update(existing)
    old_project = existing.get("COMPOSE_PROJECT_NAME", "")
    old_port = existing.get("APP_PORT", "")
    values["COMPOSE_PROJECT_NAME"] = target_project
    values["APP_PORT"] = str(selected_port)
    values["DEMO_MODE"] = "true" if demo else "false"
    if "SECRETS_DIR" not in values or not values["SECRETS_DIR"].strip():
        values["SECRETS_DIR"] = "./secrets"

    old_origins = existing.get("DJANGO_CSRF_TRUSTED_ORIGINS", "")
    default_origin_pattern = {
        f"http://127.0.0.1:{old_port},http://localhost:{old_port}",
        "http://127.0.0.1:8080,http://localhost:8080",
    }
    if not old_origins or old_origins in default_origin_pattern:
        values["DJANGO_CSRF_TRUSTED_ORIGINS"] = (
            f"http://127.0.0.1:{selected_port},http://localhost:{selected_port}"
        )

    secrets_path: Path
    if secrets_dir:
        secrets_path = Path(secrets_dir).expanduser().resolve()
        try:
            rel = secrets_path.relative_to(root.resolve())
            values["SECRETS_DIR"] = f"./{rel.as_posix()}"
        except ValueError:
            values["SECRETS_DIR"] = str(secrets_path)
    else:
        configured = values.get("SECRETS_DIR", "./secrets").strip()
        configured_path = Path(configured).expanduser()
        secrets_path = configured_path if configured_path.is_absolute() else (root / configured_path)
        secrets_path = secrets_path.resolve()

    _ensure_secrets(secrets_path, root)

    rendered = _render_env(values, example_order)
    changed = True
    if env_path.is_file():
        changed = env_path.read_text(encoding="utf-8") != rendered
    if changed:
        _atomic_write(env_path, rendered, 0o600)
        print(f".env atualizado em {env_path} (projeto {target_project}, porta {selected_port}).")
    else:
        print(f".env preservado em {env_path} (projeto {target_project}, porta {selected_port}).")

    if old_project and old_project != target_project:
        print(
            "Projeto Compose mudou de nome; volumes do projeto anterior não são reaproveitados."
        )
    return env_path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Cria .env não sensível e segredos locais sem sobrescrever valores existentes. "
            "Não executa Docker e não cria dados."
        )
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Isola o modo de demonstração com projeto Compose próprio (<nome>-demo).",
    )
    parser.add_argument(
        "--project-name",
        help=f"Nome base do projeto Compose (padrão: {DEFAULT_PROJECT} ou nome do worktree).",
    )
    parser.add_argument("--port", type=int, help=f"Porta local publicada (padrão: {DEFAULT_PORT}).")
    parser.add_argument(
        "--secrets-dir",
        help="Diretório de segredos fora do Git (padrão: ./secrets na raiz).",
    )
    parser.add_argument("--env-file", help="Arquivo .env de destino (padrão: .env na raiz).")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        env_file = Path(args.env_file).resolve() if args.env_file else None
        bootstrap(
            demo=args.demo,
            project_name=args.project_name,
            port=args.port,
            secrets_dir=args.secrets_dir,
            env_file=env_file,
        )
    except (ValueError, RuntimeError, OSError) as exc:
        print(f"Bootstrap falhou: {exc}", file=sys.stderr)
        return 1

    print("Próximos passos: docker compose config --quiet; docker compose up -d --build --wait")
    if args.demo:
        print("Dados fictícios só sob pedido: docker compose run --rm api python manage.py seed_demo")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
