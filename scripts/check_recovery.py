"""A11. Instala e recupera dois projetos Docker de teste com nomes exclusivos."""

import argparse
import os
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = """
from pathlib import Path
from smoke_accounts import Session, exercise_attempts, Edition
a,b=Session(),Session()
for session in (a,b):
    session.request('/demo/enter',201,{})
edition=Edition.objects.get(book__slug='seguranca-mais-guia-demo')
exercise_attempts(a,b,a.request(f'/editions/{edition.pk}/chapters')['results'])
Path('/app/media/anexo.bin').write_bytes(bytes(range(256)))
"""
CHECK = """
import django
django.setup()
from pathlib import Path
from modules.assessment.grading.models import Result
from modules.catalog.models import Enrollment
from modules.rewards.models import XPEvent
assert Enrollment.objects.count()==2
assert sorted(Result.objects.values_list("earned",flat=True))==[1600,1605]
assert XPEvent.objects.count()==31
assert Path('/app/media/anexo.bin').read_bytes()==bytes(range(256))
print('OK 2 matrículas, 1600 e 1605 pontos, 31 lançamentos e 256 bytes de mídia.')
"""


EXTENDED_FIXTURE = """
from modules.catalog.models import Enrollment
from modules.accounts.services import primary_membership
from modules.community.models import Cohort,Player
from modules.organizations.models import Assignment
from datetime import date
entry=Enrollment.objects.first()
m=primary_membership(entry.user)
room=Cohort.objects.create(organization=m.organization,name="Recuperação")
room.members.add(m)
Assignment.objects.create(cohort=room,edition=entry.edition,owner=m,due=date(2030,5,1))
Player.objects.create(enrollment=entry,room=room.pk,season="2026-12",active=True,answers=[0],points=10)
"""
EXTENDED_CHECK = """
from modules.community.models import Player
from modules.organizations.models import Assignment
plan=Assignment.objects.get()
player=Player.objects.get(room=plan.cohort_id)
assert player.answers==[0] and player.points==10
assert plan.cohort.members.get().user_id==player.enrollment.user_id
assert plan.edition_id==player.enrollment.edition_id
print("OK turma, atribuição, vínculo e turno da comunidade.")
"""


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return str(s.getsockname()[1])


def test(directory, previous=None):
    start = time.monotonic()
    ident = secrets.token_hex(8)
    source = "gds-a11-" + ident + "-demo"
    target = "gds-restore-" + ident
    for name in (
        "compose.yaml",
        ".env.example",
        "infra/Caddyfile",
        "tests/contracts/smoke_accounts.py",
    ):
        (directory / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, directory / name)
    shutil.copytree(
        ROOT / "scripts",
        directory / "scripts",
        ignore=shutil.ignore_patterns("__pycache__"),
    )
    compose_path = directory / "compose.yaml"
    current = compose_path.read_text(encoding="utf8")
    if previous:
        if not re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,60}", previous) or previous == "local":
            raise ValueError("Use uma etiqueta local preservada da versão anterior.")
        prior = current
        for service in ("api", "web"):
            image = "gds-academy-" + service + ":"
            subprocess.run(
                ["docker", "image", "inspect", image + previous],
                check=True,
                stdout=subprocess.DEVNULL,
            )
            prior = prior.replace(image + "local", image + previous)
        compose_path.write_text(prior, encoding="utf8")
    key = directory / "recovery.key"
    key.write_text(secrets.token_hex(32))
    key.chmod(0o600)
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith(("COMPOSE_", "DJANGO_", "APP_", "SECRETS_DIR", "DEMO_MODE"))
    }
    env.update(GDS_BACKUP_KEY=str(key), GNUPGHOME=str(directory / "gnupg"))
    (directory / "gnupg").mkdir(mode=0o700)

    def run(*args, fail=False, **kw):
        result = subprocess.run(args, cwd=directory, env=env, check=not fail, **kw)
        if fail and not result.returncode:
            raise RuntimeError("Esperava recusa da operação.")
        return result

    def script(name, *args, **kw):
        return run(sys.executable, "scripts/" + name + ".py", *args, **kw)

    def compose(name, *args, **kw):
        return run("docker", "compose", "-p", name, *args, **kw)

    port = free_port()
    for _ in range(2):
        script(
            "bootstrap",
            "--demo",
            "--project-name",
            source.removesuffix("-demo"),
            "--port",
            port,
        )
    for name in (source, target):
        assert not compose(name, "ps", "-aq", stdout=subprocess.PIPE).stdout
        assert (
            name not in run("docker", "volume", "ls", "-q", stdout=subprocess.PIPE).stdout.decode()
        )
    try:
        compose(source, "config", "--quiet")
        compose(source, "up", "-d", "--no-build", "--wait", "--wait-timeout", "150")
        script("smoke", "--url", "http://127.0.0.1:" + port)
        for _ in range(2):
            compose(source, "exec", "-T", "api", "python", "manage.py", "seed_demo")
        compose(
            source,
            "exec",
            "-T",
            "api",
            "sh",
            "-ec",
            "cat >/tmp/smoke_accounts.py",
            input=(directory / "tests/contracts/smoke_accounts.py").read_bytes(),
        )

        def execute(name, code):
            compose(
                name,
                "exec",
                "-T",
                "api",
                "python",
                "-",
                "--grading",
                "--rewards",
                input=("import sys;sys.path.insert(0,'/tmp')\n" + code).encode(),
            )

        execute(source, FIXTURE if previous else FIXTURE + EXTENDED_FIXTURE)
        execute(source, CHECK)
        script("backup", "--out", "copy.gpg")
        script("smoke", "--url", "http://127.0.0.1:" + port)
        script("restore", "--from", "copy.gpg", "--verify-only")
        (directory / "corrupt.gpg").write_bytes((directory / "copy.gpg").read_bytes()[:-40])
        script(
            "restore",
            "--from",
            "corrupt.gpg",
            "--verify-only",
            fail=True,
            stderr=subprocess.PIPE,
        )
        if previous:
            compose(source, "stop", "scheduler", "worker", "api", "web")
            compose_path.write_text(current, encoding="utf8")
            compose(source, "up", "--no-build", "-d", "--wait", "--wait-timeout", "150")
            compose(source, "exec", "-T", "api", "python", "manage.py", "migrate", "--check")
            script("smoke", "--url", "http://127.0.0.1:" + port)
            execute(source, CHECK)
            execute(
                source,
                "import django;django.setup();from modules.organizations.models import Invite;assert Invite.objects.count()==0",
            )
            print("Atualização verificada. Restaurando a versão anterior em volumes novos.")
            compose_path.write_text(prior, encoding="utf8")
        args = ["--from", "copy.gpg", "--project", target, "--port", free_port()]
        script("restore", *args)
        execute(target, CHECK if previous else CHECK + EXTENDED_CHECK)
        script("restore", *args, fail=True, stderr=subprocess.PIPE)
        execute(target, CHECK)
        execute(source, CHECK)
        print(
            "A11 OK, cópia truncada e destino ocupado recusados, duração",
            round(time.monotonic() - start, 1),
            "s",
        )
    finally:
        for name in (target, source):
            compose(name, "down", "--volumes")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(prefix="gds-a11-") as folder:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--previous-tag")
        test(Path(folder), parser.parse_args().previous_tag)
