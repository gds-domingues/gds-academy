"""Lê bytes de stdin. O operador escolhe a obra e o usuário local."""

import csv
import json
import sqlite3
import subprocess
import sys
from collections import Counter

from django.core.exceptions import ObjectDoesNotExist, PermissionDenied, ValidationError
from django.core.management.base import BaseCommand, CommandError

from modules.accounts.models import User
from modules.imports.readers import LIMIT
from modules.imports.services import ingest, register, simulate
from modules.imports.tasks import import_batch


class Command(BaseCommand):
    help = "Prévia por padrão. Envie bytes por stdin e informe o caminho relativo."

    def add_arguments(self, parser):
        parser.add_argument("--actor", required=True)
        parser.add_argument("--collection", required=True)
        parser.add_argument("--name", required=True)
        mode = parser.add_mutually_exclusive_group()
        mode.add_argument("--commit", action="store_true")
        mode.add_argument("--enqueue", action="store_true")

    def handle(self, *args, **opts):
        try:
            user = User.objects.get(pk=opts["actor"], is_active=True)
            data = sys.stdin.buffer.read(LIMIT + 1)
            params = (user, opts["collection"], opts["name"], data)
            if opts["commit"] or opts["enqueue"]:
                batch, created = register(*params)
                if opts["enqueue"]:
                    import_batch.delay(str(batch.id))
                    state = "queued"
                else:
                    state = ingest(batch.id)
                result = dict(id=str(batch.id), created=created, state=state)
            else:
                counts = Counter(r.get("error") or r["kind"] for r in simulate(*params))
                result = dict(preview=True, counts=dict(counts))
        except (
            PermissionDenied,
            ValidationError,
            ObjectDoesNotExist,
            ValueError,
            csv.Error,
            sqlite3.Error,
            subprocess.SubprocessError,
            OSError,
        ) as exc:
            raise CommandError("Fonte inválida, não autorizada ou indisponível.") from exc
        self.stdout.write(json.dumps(result))
