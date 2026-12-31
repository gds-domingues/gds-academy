"""Leitura passiva de documentos em processo separado, sem URLs ou plugins."""

import csv
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
from contextlib import closing
from pathlib import PurePosixPath
from urllib.parse import unquote


def safe_path(path):
    raw = unquote(path).strip()
    p = PurePosixPath(raw)
    if (
        not raw
        or len(raw) > 250
        or p.is_absolute()
        or ".." in p.parts
        or ":" in raw
        or "\\" in raw
        or any(ord(c) < 32 for c in raw)
        or not p.name
    ):
        raise ValueError("unsafe_path")
    return str(p)


def markdown(text, path):
    parts = re.split(r"(?m)^(?=#{1,6} +)", text)
    used = set()
    for part in parts:
        if not part.strip():
            continue
        title = part.splitlines()[0].lstrip("# ").strip() if part.startswith("#") else "Introdução"
        explicit = re.search(r"\{#([\w-]+)\}\s*$", title)
        slug = (
            explicit[1]
            if explicit
            else re.sub(r"[^\w-]+", "-", title.casefold()).strip("-") or "nota"
        )
        anchor = slug
        suffix = 1
        while anchor in used:
            suffix += 1
            anchor = f"{slug}-{suffix}"
        used.add(anchor)
        links = []
        try:
            for match in re.finditer(r"(!?)(?:\[\[([^\]]+)\]\]|\[[^\]]*\]\(([^)]+)\))", part):
                ref = (match[2] or match[3]).split("|")[0].strip()
                target, _, fragment = ref.partition("#")
                dest = (
                    safe_path(str(PurePosixPath(path).parent / safe_path(target)))
                    if target
                    else path
                )
                links.append(dict(path=dest, anchor=fragment, embed=bool(match[1])))
        except ValueError:
            yield {"error": "unsafe_link"}
            continue
        yield dict(
            kind="section",
            title=title,
            anchor=anchor,
            body=part.strip(),
            page_index=None,
            page_label=None,
            links=links,
        )


def recognize(image):
    binary = shutil.which("tesseract")
    if not binary:
        raise RuntimeError("ocr_unavailable")
    stream = io.BytesIO()
    image.save(stream, format="PNG")
    result = subprocess.run(  # noqa: S603 - binário local fixo, documento via stdin
        [binary, "stdin", "stdout", "-l", "por+eng", "--psm", "6", "tsv"],
        input=stream.getvalue(),
        capture_output=True,
        timeout=35,
        check=True,
        env={**os.environ, "OMP_THREAD_LIMIT": "1"},
    )
    words = [
        r
        for r in csv.DictReader(
            io.StringIO(result.stdout.decode()), delimiter="\t", quoting=csv.QUOTE_NONE
        )
        if r.get("text") and float(r["conf"]) >= 0
    ]
    return (
        " ".join(w["text"] for w in words),
        round(sum(float(w["conf"]) for w in words) / max(len(words), 1), 1),
    )


def parse_image(data, ext):
    from PIL import Image

    with Image.open(io.BytesIO(data), formats=["PNG", "JPEG", "WEBP"]) as image:
        if image.format != {".png": "PNG", ".jpeg": "JPEG", ".jpg": "JPEG", ".webp": "WEBP"}[ext]:
            raise ValueError("invalid_format")
        if image.width * image.height > 16000000 or getattr(image, "n_frames", 1) != 1:
            raise ValueError("image_limit")
        image.load()
        text, confidence = recognize(image.convert("RGB"))
        yield dict(
            kind="image",
            width=image.width,
            height=image.height,
            body=text,
            confidence=confidence,
            needs_review=True,
        )


def parse_pdf(data):
    import pypdfium2 as pdf

    if not data.startswith(b"%PDF-"):
        raise ValueError("invalid_pdf")
    with closing(pdf.PdfDocument(data)) as doc:
        if not 0 < len(doc) <= 2000:
            raise ValueError("page_limit")
        for i in range(len(doc)):
            page = doc[i]
            try:
                with closing(page.get_textpage()) as textpage:
                    body = textpage.get_text_bounded().strip()
                figures = []
                for obj in page.get_objects(filter=[pdf.raw.FPDF_PAGEOBJ_IMAGE]):
                    if len(figures) >= 300:
                        raise ValueError("figure_limit")
                    figures.append({"index": len(figures) + 1, "bounds": list(obj.get_bounds())})
                confidence = None
                if len(body) < 12:
                    w, h = page.get_size()
                    if not (0 < w <= 10000 and 0 < h <= 10000 and math.isfinite(w * h)):
                        raise ValueError("page_limit")
                    scale = min(3, math.sqrt(10000000 / (w * h)))
                    image = page.render(scale=scale)
                    try:
                        text, confidence = recognize(image.to_pil())
                        body = text or body
                    finally:
                        image.close()
                yield dict(
                    kind="page",
                    page_index=i + 1,
                    page_label=doc.get_page_label(i) or None,
                    body=body,
                    confidence=confidence,
                    figures=figures,
                    needs_review=True,
                )
            finally:
                page.close()


if __name__ == "__main__":
    if sys.platform.startswith("linux"):
        import resource

        resource.setrlimit(resource.RLIMIT_AS, (1200 * 1024**2, 1200 * 1024**2))
        resource.setrlimit(resource.RLIMIT_CPU, (120, 125))
    blob = sys.stdin.buffer.read(64 * 1024**2 + 1)
    if len(blob) > 64 * 1024**2:
        sys.exit(2)
    ext = sys.argv[1]
    total = 0
    for record in parse_pdf(blob) if ext == ".pdf" else parse_image(blob, ext):
        line = json.dumps(record, ensure_ascii=True)
        total += len(line)
        if total > 64 * 1024**2:
            raise ValueError("output_limit")
        print(line, flush=True)
