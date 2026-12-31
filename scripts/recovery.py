"""Operações compartilhadas de recuperação local. Requer Compose v2 e GnuPG."""

import hashlib
import json
import os
import subprocess
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ("database.dump", "media.tar")
MEDIA = ["run", "--rm", "--no-deps", "-T", "api", "tar", "-C", "/app/media"]
TABLES = [
    "catalog_enrollment",
    "grading_result",
    "rewards_xpevent",
    "learning_note",
    "catalog_chapterunlock",
    "questions_questionfamily",
    "django_migrations",
]


def dc(*args, **kwargs):
    return subprocess.run(
        ["docker", "compose", *args],
        cwd=ROOT,
        check=True,
        stdout=kwargs.pop("stdout", subprocess.PIPE),
        **kwargs,
    ).stdout


def db(command, **kwargs):
    return dc(
        "exec",
        "-T",
        "db",
        "sh",
        "-ec",
        command + ' -U "$(cat /run/secrets/db_user)" -d "$(cat /run/secrets/db_name)"',
        **kwargs,
    )


def sql(statement):
    return db("psql -XAt -v ON_ERROR_STOP=1", input=statement.encode()).decode().strip()


EXTENSIONS = (
    "accounts_membership",
    "labs_labrun",
    "career_grant",
    "tutor_consultation",
    "community_cohort",
    "community_cohort_members",
    "community_player",
    "community_player_muted",
    "community_report",
    "organizations_assignment",
    "organizations_invite",
    "exams_simulation",
    "imports_batch",
    "imports_record",
)


def snapshot(expected=None):
    # Impressão estável das linhas para comparar histórico, e não só totais.
    rows = {}
    present = set(sql("SELECT tablename FROM pg_tables WHERE schemaname='public';").splitlines())
    tables = TABLES + [name for name in EXTENSIONS if name in present]
    if expected is not None:
        if not set(TABLES) <= set(expected) <= set(tables):
            raise ValueError("Conjunto de tabelas incompatível.")
        tables = [table for table in tables if table in expected]
    for table in tables:
        digest = hashlib.sha256()
        with tempfile.TemporaryFile() as f:
            query = f'COPY (SELECT row_to_json(t)::text FROM {table} t ORDER BY row_to_json(t)::text COLLATE "C") TO STDOUT;'
            db("psql -XAt -v ON_ERROR_STOP=1", input=query.encode(), stdout=f)
            f.seek(0)
            count = 0
            for count, row in enumerate(f, 1):
                digest.update(row)
        rows[table] = [count, digest.hexdigest()]
    return rows


def checksum(file):
    h = hashlib.sha256()
    for chunk in iter(lambda: file.read(1024 * 1024), b""):
        h.update(chunk)
    return h.hexdigest()


def inventory(work):
    files = {}
    for name in DATA:
        with (work / name).open("rb") as f:
            files[name] = checksum(f)
    return {"sha256": files, "media": media_hashes(work / "media.tar")}


def media_hashes(path):
    files = {}
    with tarfile.open(path, "r:") as tar:
        for item in tar:
            parts = Path(item.name)
            if (
                item.name.startswith("/")
                or "\\" in item.name
                or ":" in item.name
                or ".." in parts.parts
                or not (item.isdir() or item.isfile())
            ):
                raise ValueError("Entrada inválida na mídia privada.")
            if item.isfile():
                if str(parts) in files:
                    raise ValueError("Anexo duplicado.")
                with tar.extractfile(item) as fp:
                    files[str(parts)] = checksum(fp)
    return files


def private_key():
    key = Path(os.getenv("GDS_BACKUP_KEY", "~/.config/gds/backup.key")).expanduser()
    if (
        key.is_symlink()
        or not key.is_file()
        or len(key.read_bytes().split(b"\n")[0]) < 32
        or (os.name == "posix" and key.stat().st_mode & 0o077)
    ):
        raise ValueError("Configure uma chave privada de recuperação conforme o manual.")
    return key


def crypt(source, dest, decrypt=False):
    key = private_key()
    action = ["--decrypt"] if decrypt else ["--symmetric", "--cipher-algo", "AES256"]
    with dest.open("xb") as output:
        try:
            subprocess.run(
                [
                    "gpg",
                    "--batch",
                    "--no-symkey-cache",
                    "--pinentry-mode",
                    "loopback",
                    "--passphrase-file",
                    str(key),
                    "--output",
                    "-",
                    *action,
                    str(source),
                ],
                stdout=output,
                check=True,
            )
        except BaseException:
            output.close()
            dest.unlink(missing_ok=True)
            raise


def configuration():
    config = json.loads(dc("config", "--format", "json"))
    return config["name"], config["services"]["api"]["environment"]["DEMO_MODE"] == "true"
