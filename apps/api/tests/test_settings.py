from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from config.settings import _postgres_from_url, build_database_config

API_DIR = Path(__file__).resolve().parent.parent


def _clear_db_env(monkeypatch) -> None:
    for name in (
        "DATABASE_URL",
        "DJANGO_DB_ENGINE",
        "DJANGO_SQLITE_PATH",
        "POSTGRES_HOST",
        "POSTGRES_PORT",
        "POSTGRES_DB",
        "POSTGRES_DB_FILE",
        "POSTGRES_USER",
        "POSTGRES_USER_FILE",
        "POSTGRES_PASSWORD",
        "POSTGRES_PASSWORD_FILE",
    ):
        monkeypatch.delenv(name, raising=False)


def test_sqlite_is_local_default(monkeypatch) -> None:
    _clear_db_env(monkeypatch)

    config = build_database_config()

    assert config["ENGINE"] == "django.db.backends.sqlite3"
    assert config["NAME"].endswith("db.sqlite3")


def test_postgres_reads_credentials_from_secret_files(monkeypatch, tmp_path) -> None:
    _clear_db_env(monkeypatch)
    password_file = tmp_path / "db_password"
    password_file.write_text("senha-ficticia-forte-123456\n", encoding="utf-8")
    monkeypatch.setenv("DJANGO_DB_ENGINE", "postgres")
    monkeypatch.setenv("POSTGRES_HOST", "db")
    monkeypatch.setenv("POSTGRES_PORT", "5432")
    monkeypatch.setenv("POSTGRES_DB", "gds_teste")
    monkeypatch.setenv("POSTGRES_USER", "gds_api")
    monkeypatch.setenv("POSTGRES_PASSWORD_FILE", str(password_file))

    config = build_database_config()

    assert config == {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": "gds_teste",
        "USER": "gds_api",
        "PASSWORD": "senha-ficticia-forte-123456",
        "HOST": "db",
        "PORT": "5432",
    }


def test_database_url_is_supported() -> None:
    config = _postgres_from_url("postgresql://gds%5Fapi:p%40ss@db:5433/gds_teste")

    assert config["NAME"] == "gds_teste"
    assert config["USER"] == "gds_api"
    assert config["PASSWORD"] == "p@ss"
    assert config["HOST"] == "db"
    assert config["PORT"] == "5433"


def test_production_refuses_missing_or_weak_secrets() -> None:
    env = os.environ.copy()
    for key in list(env):
        if key.startswith(("DJANGO_", "POSTGRES_", "REDIS_", "DATABASE_URL")):
            env.pop(key)
    env.update(
        {
            "DJANGO_ENV": "production",
            "DJANGO_ALLOWED_HOSTS": "app.example.test",
            "DJANGO_CSRF_TRUSTED_ORIGINS": "https://app.example.test",
            "DJANGO_DB_ENGINE": "postgres",
            "POSTGRES_HOST": "db",
            "POSTGRES_DB": "gds_prod_ficticio",
            "POSTGRES_USER": "gds_api",
            "POSTGRES_PASSWORD": "postgres",
            "REDIS_HOST": "redis",
            "REDIS_PASSWORD": "redis",
        }
    )

    result = subprocess.run(
        [sys.executable, "manage.py", "check"],
        cwd=API_DIR,
        env=env,
        capture_output=True,
        text=True,
        check=False,
        timeout=60,
    )

    assert result.returncode != 0
    assert "DJANGO_SECRET_KEY" in (result.stderr + result.stdout)
