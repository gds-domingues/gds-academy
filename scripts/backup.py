"""Copia PostgreSQL e mídia sob uma janela sem escritores."""

import argparse
import datetime
import json
import os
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
    private_key,
    snapshot,
    sql,
)


def backup(out):
    private_key()
    project, demo = configuration()
    writers = ["scheduler", "api", "worker"]
    active = dc("ps", "--status", "running", "--services").decode().split()
    if not set(writers + ["db"]) <= set(active):
        raise ValueError("Exige instalação em execução.")
    if out.exists():
        raise FileExistsError(out)
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        try:
            dc("stop", *writers)
            if set(writers + ["migrate"]) & set(
                dc("ps", "--status", "running", "--services").decode().split()
            ):
                raise RuntimeError("Escritor em execução.")
            rows = snapshot()
            with (work / DATA[0]).open("wb") as fp:
                db("pg_dump -Fc --no-owner --no-acl", stdout=fp)
            with (work / DATA[1]).open("wb") as fp:
                dc(*MEDIA, "-cf", "-", ".", stdout=fp)
        finally:
            dc(
                "up",
                "--no-deps",
                "--no-build",
                "--no-recreate",
                "-d",
                "--wait",
                *writers,
            )
        manifest = dict(
            version=1,
            source=project,
            demo=demo,
            postgres=sql("SHOW server_version;"),
            utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
            rows=rows,
            **inventory(work),
        )
        (work / "manifest.json").write_text(json.dumps(manifest), encoding="utf8")
        with tarfile.open(work / "archive.tar", "w") as archive:
            for name in (*DATA, "manifest.json"):
                archive.add(work / name, arcname=name)
        out.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        crypt(work / "archive.tar", out)
        print("Cópia protegida.", len(manifest["media"]), "anexos.")


if __name__ == "__main__":
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    backup(parser.parse_args().out)
