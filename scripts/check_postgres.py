"""Executa pytest em PostgreSQL descartável sem expor portas ou usar o banco do aluno."""

from pathlib import Path
import subprocess
import uuid


def main():
    root = Path(__file__).resolve().parents[1]
    project = f"gds-test-{uuid.uuid4().hex[:12]}"
    compose = ["docker", "compose", "-p", project, "-f", "compose.yaml", "-f", "infra/test.yaml"]
    try:
        subprocess.run([*compose, "build", "test"], cwd=root, check=True)
        subprocess.run([*compose, "up", "-d", "--wait", "db"], cwd=root, check=True)
        subprocess.run([*compose, "run", "--rm", "--no-deps", "test"], cwd=root, check=True)
    finally:
        subprocess.run([*compose, "down"], cwd=root, check=True)


if __name__ == "__main__":
    main()
