"""Corpo enviado apenas pelo ensaio em banco tmpfs recém-criado."""

import json
import os
import platform
import resource
import sys
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from copy import copy
from threading import Barrier
from unittest.mock import patch
from uuid import uuid4
import django

django.setup()
from django.conf import settings
from django.core.management import call_command
from django.db import connection, connections
from modules.accounts.models import User
from modules.catalog.models import Chapter, ChapterObjective
from modules.catalog.services import enroll
from modules.assessment.attempts import services as attempts
from modules.assessment.grading.models import Result
from modules.assessment.grading.services import retry, submit
from modules.insights.services import scope, dashboard
from modules.questions.models import QuestionFamily, QuestionVersion, QuestionChoice, QuestionReview
from modules.questions.services import selectable_versions
from modules.rewards.models import Evidence


def log(*args):
    print(*args, file=sys.stderr, flush=True)


def seed():
    assert settings.DEMO_MODE and not settings.IS_PRODUCTION and connection.vendor == "postgresql"
    assert not connection.introspection.table_names()
    call_command("migrate", interactive=False, verbosity=0)
    call_command("seed_demo", verbosity=0)
    first = Chapter.objects.get(edition__book__slug="seguranca-mais-guia-demo", position=1)
    pool = list(selectable_versions(chapter=first))
    for pos in range(1, 26):
        ch, new = Chapter.objects.get_or_create(
            edition=first.edition, position=pos, defaults={"title": f"Ensaio {pos}"}
        )
        if new:
            for item in ChapterObjective.objects.filter(chapter=first):
                ChapterObjective.objects.create(
                    chapter=ch, objective=item.objective, position=item.position
                )
        examples = list(selectable_versions(chapter=ch)) if not new else pool
        n = 401 - QuestionFamily.objects.filter(chapter=ch).count()
        families = []
        versions = []
        choices = []
        reviews = []
        for j in range(n):
            key = f"load-{pos}-{j}"
            source = examples[j % len(examples)]
            family = QuestionFamily(chapter=ch, code=key, origin="demo")
            families.append(family)
            row = copy(source)
            row.pk = uuid4()
            row.family = family
            row.external_id = key
            row.source_page_index = None
            row.stem = f"Simulação {pos}/{j} · " + source.stem
            versions.append(row)
            reviews.append(QuestionReview(version=row, outcome="approved"))
            for option in source.choices.all():
                choice = copy(option)
                choice.pk = uuid4()
                choice.version = row
                choices.append(choice)
        for model, rows in [
            (QuestionFamily, families),
            (QuestionVersion, versions),
            (QuestionChoice, choices),
            (QuestionReview, reviews),
        ]:
            model.objects.bulk_create(rows, batch_size=500)
    with connection.cursor() as cursor:
        cursor.execute("ANALYZE")
    all_versions = selectable_versions(edition=first.edition)
    assert all_versions.count() == 10025
    assert all_versions.values("family_id").distinct().order_by().count() == 10025
    return first


def original(chapter):
    return selectable_versions(chapter=chapter).order_by("family_id", "-version")


def phase(label, users, seconds, loops=0):
    timings = defaultdict(list)
    counts = defaultdict(list)
    window = defaultdict(list)
    barrier = Barrier(len(users))

    def worker(index):
        user = users[index]
        prev = None
        count = 0

        def sql(execute, sql, params, many, context):
            nonlocal count
            count += 1
            return execute(sql, params, many, context)

        def measure(key, fn, *a):
            nonlocal count
            count = 0
            start = time.perf_counter()
            with connection.execute_wrapper(sql):
                value = fn(*a)
            elapsed = (time.perf_counter() - start) * 1000
            timings[key].append(elapsed)
            if time.monotonic() <= deadline:
                window[key].append(elapsed)
            counts[key].append(count)
            return value

        try:
            barrier.wait(timeout=30)
            deadline = time.monotonic() + seconds
            if seconds:
                time.sleep(index * min(0.33, seconds / len(users) / 3))
            n = 0
            while n < loops or time.monotonic() < deadline:
                n += 1
                measure(
                    "search",
                    lambda: (
                        selectable_versions(edition=chapter.edition)
                        .filter(stem__icontains="Simulação")
                        .count()
                    ),
                )
                exam, created = (
                    measure("open", retry, user, prev)
                    if prev
                    else measure("open", attempts.start, user, chapter.pk)
                )
                assert created and len(exam["items"]) == 20 and exam["repeated"] == 0
                for item in exam["items"]:
                    if seconds:
                        time.sleep(max(0, min(1.5, deadline - time.monotonic())))
                    measure(
                        "save",
                        attempts.save,
                        user,
                        exam["id"],
                        item["slot"],
                        {"selected": item["options"][0]["id"], "revision": 0},
                    )
                result = measure("close", submit, user, exam["id"], str(uuid4()))
                assert result["earned"] == sum(i["credit"] for i in result["items"])
                assert result["passed"] == (result["earned"] > 1600)
                measure("dashboard", lambda: dashboard(user, *scope(user)))
                if result["passed"]:
                    break
                prev = exam["id"]
        finally:
            connections.close_all()

    log("Início", label, len(users), time.strftime("%H:%M:%S"))
    start = time.monotonic()
    cpu = time.process_time()
    with ThreadPoolExecutor(len(users)) as pool:
        list(pool.map(worker, range(len(users))))
    data = {
        "seconds": round(time.monotonic() - start, 2),
        "cpu_seconds": round(time.process_time() - cpu, 2),
        "ms": {k: summarize(v) for k, v in timings.items()},
        "queries": {k: summarize(v) for k, v in counts.items()},
        "window_ms": {k: summarize(v) for k, v in window.items()},
    }
    log("Fim", label, data["seconds"], "s", data["ms"]["open"])
    return data


duration, workers = map(int, sys.argv[1:])
chapter = seed()
log("Banco pronto, 10025 famílias fictícias")
people = []
for i in range(workers + 2):
    account = User.objects.create_user(f"carga{i}")
    enroll(account, chapter.edition_id)
    people.append(account)
out = {
    "python": platform.python_version(),
    "postgres": connection.pg_version,
    "cpus": os.cpu_count(),
    "users": workers,
    "duration": duration,
    "families": 10025,
    "chapters": 25,
}
with patch.object(attempts, "candidate_pool", original):
    out["before"] = phase("original", people[:1], 0, 8)
out["after"] = phase("reduzida", people[1:2], 0, 8)
out["concurrent"] = phase("carga", people[2:], duration)
out["rss_kib"] = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
out["results"] = Result.objects.count()
out["evidence"] = Evidence.objects.count()
assert out["results"] == sum(out[k]["ms"]["close"]["n"] for k in ["before", "after", "concurrent"])
assert out["evidence"] == 20 * out["results"]
out["errors"] = 0
print(json.dumps(out))
