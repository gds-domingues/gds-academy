"""Valida a cópia ou restaura exclusivamente em um projeto Compose novo."""

import argparse
import json
import os
import re
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path

from recovery import (
    DATA,
    MEDIA,
    configuration,
    crypt,
    db,
    dc,
    inventory,
    media_hashes,
    snapshot,
    sql,
)
from smoke import run_smoke


def verify(source, work):
    crypt(source, work / "archive.tar", decrypt=True)
    with tarfile.open(work / "archive.tar", "r:") as tar:
        if sorted(tar.getnames()) != sorted((*DATA, "manifest.json")) or not all(
            m.isfile() for m in tar
        ):
            raise ValueError("Arquivo incompatível.")
        for item in tar:
            with tar.extractfile(item) as src, (work / item.name).open("xb") as dest:
                shutil.copyfileobj(src, dest)
    meta = json.loads((work / "manifest.json").read_text(encoding="utf8"))
    if meta["version"] != 1 or any(
        meta[k] != value for k, value in inventory(work).items()
    ):
        raise ValueError("Manifesto ou integridade inválidos.")
    print("Integridade confirmada.", len(meta["media"]), "anexos.")
    return meta


def restore(work, meta, project, port):
    if not re.fullmatch("gds-restore-[a-z0-9-]+", project) or project == meta["source"]:
        raise ValueError("Informe projeto novo com prefixo gds-restore-.")
    if not 1024 <= port <= 65535:
        raise ValueError("Porta inválida.")
    os.environ.update(
        COMPOSE_PROJECT_NAME=project,
        APP_BIND="127.0.0.1",
        APP_PORT=str(port),
        DJANGO_CSRF_TRUSTED_ORIGINS=f"http://127.0.0.1:{port}",
    )
    if configuration() != (project, meta["demo"]):
        raise ValueError("Destino incompatível com origem.")
    config = json.loads(dc("config", "--format", "json"))
    volumes = {v["name"] for v in config["volumes"].values()}
    existing = (
        subprocess.check_output(["docker", "volume", "ls", "-q"]).decode().split()
    )
    if (
        volumes != {project + "_" + k for k in ("db_data", "media_data", "redis_data")}
        or volumes.intersection(existing)
        or dc("ps", "-aq").strip()
    ):
        raise ValueError("O destino precisa de volumes novos e nenhum contêiner.")
    dc("up", "--no-build", "-d", "--wait", "db")
    if sql("SELECT count(*) FROM pg_tables WHERE schemaname='public';") != "0":
        raise ValueError("Banco de destino ocupado.")
    if sql("SHOW server_version;").split(".")[0] != meta["postgres"].split(".")[0]:
        raise ValueError("Versão principal de PostgreSQL incompatível.")
    with (work / DATA[0]).open("rb") as fp:
        db(
            "pg_restore --exit-on-error --single-transaction --no-owner --no-acl",
            stdin=fp,
        )
    if snapshot(meta["rows"]) != meta["rows"]:
        raise ValueError("Histórico divergente.")
    with (work / DATA[1]).open("rb") as fp:
        dc(*MEDIA, "--no-same-owner", "--no-same-permissions", "-xf", "-", stdin=fp)
    with (work / "check.tar").open("wb") as fp:
        dc(*MEDIA, "-cf", "-", ".", stdout=fp)
    if media_hashes(work / "check.tar") != meta["media"]:
        raise ValueError("Anexos divergentes.")
    dc("up", "--no-build", "-d", "--wait", "--wait-timeout", "150")
    if run_smoke(f"http://127.0.0.1:{port}"):
        raise RuntimeError("Falha de saúde após recuperação.")
    print("Restaurado", project, "com matrículas, histórico e anexos conferidos.")


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from", type=Path, required=True, dest="source")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--verify-only", action="store_true")
    mode.add_argument("--project")
    parser.add_argument("--port", type=int, default=18080)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        meta = verify(args.source, work)
        if args.project:
            restore(work, meta, args.project, args.port)
