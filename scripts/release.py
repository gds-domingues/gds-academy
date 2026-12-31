"""Gera um pacote Docker local a partir dos contextos da API e da interface."""

import hashlib
import json
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSION = json.loads((ROOT / "apps/web/package.json").read_text())["version"]
NAME = f"gds-academy-{VERSION}-linux-amd64"
OUTPUT = ROOT / "releases"
FILES = (
    "infra/Caddyfile",
    "scripts/bootstrap.py",
    "scripts/smoke.py",
    "scripts/backup.py",
    "scripts/recovery.py",
    "scripts/restore.py",
    "docs/assets/funcionamento.png",
    "docs/assets/funcionamento.svg",
    ".env.example",
)


def docker(*args):
    return subprocess.check_output(["docker", *args], cwd=ROOT, text=True).strip()


def checksum(file, base):
    sha = hashlib.sha256()
    with file.open("rb") as stream:
        for data in iter(lambda: stream.read(1024 * 1024), b""):
            sha.update(data)
    return f"{sha.hexdigest()}  {file.relative_to(base)}\n"


def images(folder):
    if f'version = "{VERSION}"' not in (ROOT / "apps/api/pyproject.toml").read_text():
        raise ValueError("Versões da API e da interface divergentes.")
    if (
        docker("version", "--format", "{{.Server.Os}}/{{.Server.Arch}}")
        != "linux/amd64"
    ):
        raise ValueError("Gere esta distribuição em Linux amd64.")
    config = json.loads(
        docker(
            "compose",
            "-f",
            "compose.yaml",
            "--env-file",
            ".env.example",
            "config",
            "--no-interpolate",
            "--no-normalize",
            "--no-path-resolution",
            "--no-env-resolution",
            "--format",
            "json",
        )
    )
    config["name"] = "${COMPOSE_PROJECT_NAME:?Execute instalar.py}"
    tags = {}
    for app in ("api", "web"):
        tag = f"gds-academy-{app}:{VERSION}"
        subprocess.run(
            [
                "docker",
                "build",
                "--platform",
                "linux/amd64",
                "--label",
                f"org.opencontainers.image.version={VERSION}",
                "--label",
                f"org.opencontainers.image.title=GDS Academy {app}",
                "-t",
                tag,
                "-f",
                f"infra/{app}/Dockerfile",
                f"apps/{app}",
            ],
            cwd=ROOT,
            check=True,
        )
        tags[f"gds-academy-{app}:local"] = tag
    for name in ("db", "redis", "proxy"):
        ref = config["services"][name]["image"]
        if "@sha256:" not in ref:
            raise ValueError(f"Imagem sem digest em {name}")
        if subprocess.run(
            ["docker", "image", "inspect", ref],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        ).returncode:
            subprocess.run(
                ["docker", "pull", "--platform", "linux/amd64", ref], check=True
            )
        tags[ref] = f"gds-academy-{name}:{VERSION}"
        docker("tag", ref, tags[ref])
    for service in config["services"].values():
        service.pop("build", None)
        service["image"] = tags[service["image"]]
        service["pull_policy"] = "never"
    # JSON é um subconjunto de YAML. Preserve os placeholders e caminhos relativos.
    (folder / "compose.yaml").write_text(json.dumps(config, indent=2) + "\n")
    (folder / "imagens.json").write_text(json.dumps(tags, indent=2) + "\n")
    docker(
        "image",
        "save",
        "--platform",
        "linux/amd64",
        "-o",
        str(folder / "imagens.tar"),
        *tags.values(),
    )


def main():
    OUTPUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / NAME
        base.mkdir()
        for filename in FILES:
            dest = base / filename
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / filename, dest)
        source = ROOT / "infra/release"
        shutil.copyfile(source / "instalar.py", base / "instalar.py")
        guide = (source / "README.md").read_text(encoding="utf-8")
        (base / "README.md").write_text(
            guide.replace("../../docs/", "docs/"), encoding="utf-8"
        )
        images(base)
        (base / "SHA256SUMS").write_text(
            "".join(
                checksum(file, base)
                for file in sorted(base.rglob("*"))
                if file.is_file()
            )
        )
        archive = Path(tmp) / f"{NAME}.tar.gz"
        with tarfile.open(archive, "w:gz", compresslevel=2) as package:
            package.add(base, arcname=NAME)
        target = OUTPUT / archive.name
        shutil.copyfile(archive, target)
        target.with_suffix(".gz.sha256").write_text(checksum(target, OUTPUT))
        print(target)


if __name__ == "__main__":
    main()
