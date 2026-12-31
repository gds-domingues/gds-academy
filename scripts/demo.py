"""Inicia a demonstração local com a trilha Security+ e os exemplos originais."""

import argparse
import os
import subprocess
from pathlib import Path

from bootstrap import _parse_env_file, bootstrap
from smoke import run_smoke

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, help="Porta local da primeira instalação")
    parser.add_argument(
        "--project-name", help="Nome base de uma nova instalação Compose"
    )
    args = parser.parse_args()
    env_file = ROOT / ".env"
    if not env_file.exists():
        bootstrap(
            demo=True, project_name=args.project_name or "gds-aurora", port=args.port
        )
    elif args.project_name:
        raise SystemExit("Esta pasta já tem um projeto. Execute sem --project-name.")
    values = _parse_env_file(env_file)
    project = values.get("COMPOSE_PROJECT_NAME", "")
    if (
        values.get("DEMO_MODE") != "true"
        or not project.endswith("-demo")
        or values.get("APP_BIND") != "127.0.0.1"
        or values.get("DJANGO_ENV") == "production"
    ):
        raise SystemExit(
            "Instalação incompatível. Use uma pasta nova para a demonstração local."
        )
    port = int(values["APP_PORT"])
    if args.port is not None and args.port != port:
        raise SystemExit(f"Esta instalação já usa a porta {port}. Execute sem --port.")
    if not (ROOT / values["SECRETS_DIR"] / "db_password").is_file():
        raise SystemExit(
            "Segredos locais ausentes. Restaure os arquivos da instalação."
        )

    def compose(*parts):
        subprocess.run(
            ["docker", "compose", "--env-file", str(env_file), "-p", project, *parts],
            cwd=ROOT,
            env={**os.environ, **values},
            check=True,
        )

    compose("config", "--quiet")
    compose("up", "-d", "--build", "--wait", "--wait-timeout", "240")
    for command in ("seed_demo", "seed_security_plus"):
        compose("exec", "-T", "api", "python", "manage.py", command)
    url = f"http://127.0.0.1:{port}"
    errors = run_smoke(url)
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Abra {url}/trilha  ·  Usuário aluno  ·  Senha aluno")
    print("Uso local. As pessoas com esse login compartilham o progresso.")


if __name__ == "__main__":
    main()
