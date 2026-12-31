"""Executar no Ubuntu do WSL a partir da raiz. Nunca usa o banco do piloto."""

import argparse
import json
import subprocess
import uuid
from pathlib import Path

root = Path(__file__).resolve().parents[2]
here = Path(__file__).parent
parser = argparse.ArgumentParser()
parser.add_argument("--seconds", type=int, default=300)
parser.add_argument("--users", type=int, default=20)
args = parser.parse_args()
if not 1 <= args.users <= 30 or not 1 <= args.seconds <= 900:
    parser.error("Use de 1 a 30 usuários e de 1 a 900 segundos.")
name = "gds-load-" + uuid.uuid4().hex
cmd = ["docker", "compose", "-p", name, "-f", "compose.yaml", "-f", "infra/test.yaml"]


def dc(*params, **kw):
    return subprocess.run([*cmd, *params], check=True, cwd=root, **kw)


try:
    dc("build", "test", stdout=subprocess.DEVNULL)
    dc("up", "-d", "--wait", "db")
    body = (here / "metrics.py").read_text() + "\n" + (here / "workload.py").read_text()
    result = dc(
        "run",
        "--rm",
        "-T",
        "--no-deps",
        "-e",
        "DEMO_MODE=true",
        "-e",
        "DJANGO_SETTINGS_MODULE=config.settings",
        "test",
        "python",
        "-u",
        "-",
        str(args.seconds),
        str(args.users),
        input=body,
        text=True,
        stdout=subprocess.PIPE,
    )
    report = json.loads(result.stdout.splitlines()[-1])
    print(json.dumps(report, indent=2))
    out = root / "test-results" / ("load-" + str(args.seconds) + ".json")
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf8")
finally:
    dc("down")
