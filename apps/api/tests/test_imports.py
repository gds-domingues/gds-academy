import csv
import io
import json
import shutil
import sqlite3
from contextlib import closing

import pytest
from django.core.exceptions import PermissionDenied
from PIL import Image, ImageDraw, ImageFont

from modules.catalog.models import Book, Edition
from modules.content.models import Asset
from modules.imports import services
from modules.imports.models import Batch, Collection
from modules.imports.readers import preview
from modules.imports.tasks import import_batch
from modules.questions.demo import DATA_DIR, DEMO_FILES, load_demo_rows
from modules.taxonomy import vocabulary

from .conftest import make_user


@pytest.fixture
def editor(db, settings, tmp_path):
    settings.MEDIA_ROOT = tmp_path
    user = make_user("autor_importacao")
    member = user.memberships.get()
    member.role = "author"
    member.save()
    edition = Edition.objects.create(book=Book.objects.create(slug="simulado", title="Ensaio"))
    col = Collection.objects.create(
        edition=edition,
        organization=member.organization,
        created_by=user,
        reference="autorização sintética",
        can_process=True,
    )
    return user, col


def test_preview_and_restart(editor, monkeypatch):
    user, col = editor
    q1, q2 = load_demo_rows(DATA_DIR / DEMO_FILES[1])[:2]
    q1["status"] = "published"
    lines = [
        json.dumps(q1),
        "{",
        json.dumps(q2),
        json.dumps({**q1, "options": list(reversed(q1["options"]))}),
    ]
    data = "\n".join(lines).encode()
    rows = list(services.simulate(user, col.pk, "prova.jsonl", data))
    assert not Batch.objects.exists() and not Asset.objects.exists()
    assert rows[0]["data"]["status"] == "draft"
    assert rows[1]["error"] == "invalid_question" and rows[3]["error"] == "duplicate"
    batch, created = services.register(user, col.pk, "prova.jsonl", data)
    assert created and services.register(user, col.pk, "prova.jsonl", data) == (batch, False)
    original = services.store

    def stop(uid, row):
        if row["position"] == 3:
            raise InterruptedError
        original(uid, row)

    with monkeypatch.context() as m:
        m.setattr(services, "store", stop)
        assert import_batch.run(str(batch.id)) == "quarantined"
        assert batch.records.count() == 2
    assert import_batch.run(str(batch.id)) == "partial"
    assert import_batch.run(str(batch.id)) == "partial"
    assert batch.records.count() == 4 and batch.records.filter(state="draft").count() == 2
    other, _ = services.register(user, col.pk, "outro.jsonl", data)
    assert (
        services.ingest(other.id) == "partial" and not other.records.filter(state="draft").exists()
    )
    with pytest.raises(PermissionDenied):
        list(services.simulate(make_user("aluno_sem_obra"), col.id, "notas.md", b"x"))
    col.can_process = False
    col.save()
    with pytest.raises(PermissionDenied):
        services.ingest(batch.id)


def test_tabular():
    row = load_demo_rows(DATA_DIR / DEMO_FILES[1])[0]
    values = {k: v if isinstance(v, str) else json.dumps(v) for k, v in row.items()}
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(values))
    writer.writeheader()
    writer.writerow(values)
    csv_rows = list(preview("rows.csv", out.getvalue().encode()))
    assert csv_rows[0]["data"]["source"]["record_id"] == row["external_id"]
    with closing(sqlite3.connect(":memory:")) as conn:
        conn.execute(
            "CREATE TABLE questions(schema_version,external_id,version,language,"
            "edition_id,chapter_id,objective_id,difficulty,tags,source,stem,options,"
            "explanation,status)"
        )
        cols = [r[1] for r in conn.execute("PRAGMA table_info(questions)")]
        conn.execute(
            "INSERT INTO questions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)", [values[k] for k in cols]
        )
        data = conn.serialize()
        assert list(preview("origem.sqlite", data)) == csv_rows
        assert conn.serialize() == data
    with pytest.raises(ValueError):
        list(preview("origem.sqlite", b"not a database"))


def test_obsidian(editor):
    user, col = editor
    blob = (
        b"---\narea: teste\n---\n# Nota {#ancora}\n![[figura.png]] "
        b"[[outro.md#trecho]]\n| a | b |\n# Link\n[x](https://example.org)\n# Perigo\n![[../x]]"
    )
    batch, _ = services.register(user, col.id, "pasta/origem.md", blob)
    assert services.ingest(batch.id) == "partial"
    record = batch.records.get(position=2)
    assert record.payload["anchor"] == "ancora" and record.payload["page_index"] is None
    assert services.linked_assets(record)[0]["asset"] is None
    assert services.linked_assets(record)[1]["anchor"] == "trecho"
    assert batch.records.filter(error="unsafe_link").count() == 2
    for unsafe in ("../fonte.md", "C:\\pasta.md", "%2e%2e/x.md", "/absoluto/x.md", "doc.docm"):
        with pytest.raises(ValueError):
            services.register(user, col.pk, unsafe, b"x")
    corrupt, _ = services.register(user, col.pk, "figura.png", b"invalid")
    assert services.ingest(corrupt.id) == "quarantined"


@pytest.mark.skipif(not shutil.which("tesseract"), reason="OCR instalado na imagem do worker")
def test_scanned_documents(editor):
    user, col = editor
    images = []
    for label in ("CONTROLE 123", "ACESSO 456"):
        image = Image.new("RGB", (640, 140), "white")
        font = ImageFont.truetype("DejaVuSans.ttf", 56)
        ImageDraw.Draw(image).text((30, 24), label, font=font, fill="black")
        images.append(image)
    stream = io.BytesIO()
    images[0].save(stream, format="PDF", save_all=True, append_images=images[1:])
    batch, _ = services.register(user, col.pk, "teste.pdf", stream.getvalue())
    assert services.ingest(batch.pk) == "ready"
    assert list(batch.asset.pages.values_list("physical_index", flat=True)) == [1, 2]
    for i, r in enumerate(batch.records.all(), 1):
        assert ("123" if i == 1 else "456") in r.payload["body"]
        assert r.payload["page_index"] == i and r.payload["figures"][0]["bounds"]
        assert r.payload["confidence"] > 0 and r.payload["needs_review"]
    stream = io.BytesIO()
    images[0].save(stream, format="PNG")
    figure, _ = services.register(user, col.pk, "pasta/figura.png", stream.getvalue())
    assert services.ingest(figure.pk) == "ready"
    note, _ = services.register(user, col.pk, "pasta/nota.md", b"# Nota\n![[figura.png]]")
    assert services.ingest(note.id) == "ready"
    assert services.linked_assets(note.records.get())[0]["asset"] == str(figure.asset_id)


def test_taxonomy():
    a = dict(id="a", domain="G", title="Acesso", aliases=["Acessos"])
    b = dict(id="b", domain="G", title="Equipe", requires=["a"])
    aliases, order = vocabulary(["G"], [b, a])
    assert order == ("a", "b") and aliases["acessos"] == "a"
    for invalid in ([b], [dict(a, requires=["b"]), b], [a, dict(b, aliases=["acessos"])]):
        with pytest.raises(ValueError):
            vocabulary(["G"], invalid)


def test_native_pdf_and_literal_label():
    # Uma página inteiramente textual com numeração romana definida pelo documento.
    stream = b"BT /F1 16 Tf 24 720 Td (Exemplo de controle defensivo) Tj ET"
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R /PageLabels << /Nums [0 << /S /r >>] >> >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 500 800] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
    ]
    pdf = b"%PDF-1.7\n"
    xref = b"xref\n0 6\n0000000000 65535 f \n"
    for n, obj in enumerate(objects, 1):
        xref += b"%010d 00000 n \n" % len(pdf)
        pdf += b"%d 0 obj\n" % n + obj + b"\nendobj\n"
    pdf += xref + b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF" % len(pdf)
    (row,) = list(preview("fonte.pdf", pdf))
    assert row["page_index"] == 1 and row["page_label"] == "i"
    assert row["confidence"] is None and "controle defensivo" in row["body"]


def test_local_command(editor, monkeypatch):
    from django.core.management import call_command

    user, col = editor
    for opts in ([], ["--commit"], ["--commit"]):
        monkeypatch.setattr("sys.stdin", io.TextIOWrapper(io.BytesIO(b"# Nota\ntexto privado")))
        out = io.StringIO()
        call_command(
            "import_local",
            "--actor",
            str(user.pk),
            "--collection",
            str(col.id),
            "--name",
            "teste.md",
            *opts,
            stdout=out,
        )
        assert "texto privado" not in out.getvalue()
        assert Batch.objects.count() == int(bool(opts))
    assert not json.loads(out.getvalue())["created"]
