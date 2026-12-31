"""A07. Exclusivo para o projeto descartável criado por studio.cjs."""
import time

import django
django.setup()
from django.conf import settings
from modules.accounts.models import User
from modules.imports.models import Collection
from modules.imports.services import register
from modules.imports.tasks import import_batch


def run(phase):
    assert settings.DEMO_MODE and not settings.IS_PRODUCTION
    collection = Collection.objects.get(edition__book__slug="ipe-teste")
    author = User.objects.get(username="teste_author")
    total = 600
    content = "".join(f"# Trecho {i}\nMaterial fictício.\n" for i in range(total)).encode()
    batch,created=register(author,collection.pk,"ensaio/worker.md",content)
    assert created == (phase=="start")
    if created:
        assert collection.batches.filter(digest=batch.digest).count()==1
    else:
        assert 0 < batch.records.count() < total
    import_batch.delay(str(batch.id))
    deadline=time.monotonic()+90
    while time.monotonic()<deadline:
        batch.refresh_from_db()
        count=batch.records.count()
        if created and 4<=count<total:
            print("A07 em andamento",count)
            return
        if not created and batch.state=="ready":
            assert count==total
            assert batch.records.values("position").distinct().count()==total
            assert batch.records.get(position=total).payload["title"]=="Trecho 599"
            assert register(author,collection.pk,"ensaio/worker.md",content)==(batch,False)
            print("A07 OK. 600 posições únicas após interrupção e reimportação.")
            return
        time.sleep(0.1)
    raise AssertionError("Timeout no processamento do lote de teste.")
