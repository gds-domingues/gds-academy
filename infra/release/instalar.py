"""Instalação local da GDS Academy, sem acesso ao registro de imagens."""

import argparse
import os
import secrets
import subprocess
import sys
from pathlib import Path

from scripts.bootstrap import SECRET_FILES, _parse_env_file, bootstrap
from scripts.smoke import run_smoke

ROOT = Path(__file__).resolve().parent


def run(*args):
    subprocess.run(args, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("modo", choices=["demo", "privado"])
    parser.add_argument("--porta", type=int)
    args = parser.parse_args()
    os.chdir(ROOT)
    demo = args.modo == "demo"
    env = ROOT / ".env"
    old = _parse_env_file(env)
    port = args.porta if args.porta is not None else int(old.get("APP_PORT", "8082"))
    if not 1024 <= port <= 65535:
        parser.error("Escolha uma porta entre 1024 e 65535.")
    if env.exists():
        if (
            old.get("DEMO_MODE") != str(demo).lower()
            or old.get("APP_PORT") != str(port)
            or old.get("APP_BIND") != "127.0.0.1"
            or not old.get("COMPOSE_PROJECT_NAME", "").startswith("gds-release-")
            or old.get("SECRETS_DIR") != "./secrets"
        ):
            parser.error("Use uma pasta nova para outra instalação, modo ou porta.")
        if not all((ROOT / "secrets" / name).is_file() for name in SECRET_FILES):
            parser.error("Restabeleça os segredos originais desta instalação.")
    elif (ROOT / "secrets").exists():
        parser.error("Pasta com segredos e sem .env. Confira a instalação.")
    conflicting = sorted(
        k
        for k in os.environ
        if k.startswith("COMPOSE_") or k in _parse_env_file(ROOT / ".env.example")
    )
    if conflicting:
        parser.error(
            "Abra um terminal sem essas variáveis exportadas: " + ", ".join(conflicting)
        )
    run("sha256sum", "--check", "--quiet", "SHA256SUMS")
    if (
        subprocess.check_output(
            ["docker", "version", "--format", "{{.Server.Os}}/{{.Server.Arch}}"],
            text=True,
        ).strip()
        != "linux/amd64"
    ):
        parser.error("Use Docker Engine para Linux amd64.")
    run("docker", "compose", "version")
    run("docker", "load", "-i", "imagens.tar")
    if not old:
        bootstrap(
            demo=demo, port=port, project_name="gds-release-" + secrets.token_hex(6)
        )
    cmd = ["docker", "compose"]
    run(*cmd, "config", "--quiet")
    run(
        *cmd,
        "up",
        "-d",
        "--pull",
        "never",
        "--no-build",
        "--wait",
        "--wait-timeout",
        "240",
    )
    if demo:
        run(*cmd, "exec", "-T", "api", "python", "manage.py", "seed_demo")
        run(*cmd, "exec", "-T", "api", "python", "manage.py", "seed_security_plus")
    url = f"http://127.0.0.1:{port}"
    errors = run_smoke(url)
    if errors:
        sys.exit("\n".join(errors))
    print(f"GDS Academy disponível em {url}/")


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError) as exc:
        sys.exit(f"Falha na instalação. {exc}")
