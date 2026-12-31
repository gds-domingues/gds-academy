import base64
import csv
import sqlite3
import subprocess
from collections import Counter

from django.core.exceptions import ObjectDoesNotExist, ValidationError
from django.db import IntegrityError
from django.db.models import Count
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from base.exceptions import APIError
from modules.accounts.models import Role
from modules.accounts.serializers import ERROR_RESPONSES, ErrorSerializer
from modules.catalog.models import ChapterObjective, Origin
from modules.imports.services import register, simulate
from modules.imports.tasks import import_batch
from modules.questions.services import selectable_versions
from modules.questions.validation import QuestionValidationError

from .editorial import (
    collections,
    decide,
    lesson_body,
    queue,
    records,
    require,
    staff,
    submit_item,
    usable,
)
from .models import AssetStatus


class StudioCommandSerializer(serializers.Serializer):
    collection = serializers.UUIDField()
    action = serializers.CharField(max_length=30)
    payload = serializers.DictField(required=False)


class StudioResponseSerializer(serializers.Serializer):
    result = serializers.DictField()


ERRORS = {**ERROR_RESPONSES, 409: ErrorSerializer}


def summary(item):
    return dict(
        id=item.pk,
        kind=item.kind,
        title=item.content.get("title") or item.content.get("stem"),
        revision=item.revision,
        state=item.state,
    )


def detail(user, item, student=False):
    content = item.content
    options = content.get("options", [])
    safe = {"kind": item.kind}
    if item.kind == "question":
        safe.update(stem=content["stem"], options=[o["text"] for o in options])
    else:
        safe.update(content)
        safe["body"] = lesson_body(item)
    if student:
        return safe
    mine = item.author_id == user.pk
    comparing = item.reviewer_id == user.pk or (
        staff(user).role == Role.ADMIN and item.reviewer_id is not None
    )
    source = item.source
    data = {
        **summary(item),
        "mine": mine,
        "assigned": item.reviewer_id == user.pk,
        "blind": safe,
        "source": source.pk,
        "source_text": source.payload["body"],
        "page": source.payload.get("page_label"),
        "index": source.payload.get("page_index"),
        "anchor": source.payload.get("anchor"),
        "map": ChapterObjective.objects.get(chapter=item.chapter, objective=item.objective).pk,
        "image": item.image_id,
    }
    if mine or comparing:
        data.update(
            content=content,
            ranking=item.ranking,
            history=list(item.decisions.order_by("pk").values("action", "note", "created_at")),
        )
    return data


def panel(user, col, payload):
    role = staff(user).role
    index = payload.get("page", 1)
    require(type(index) is int and 1 <= index <= 100000)
    start = (index - 1) * 40
    base = queue(col)
    qs = base.order_by("-created_at")
    if payload.get("state"):
        qs = qs.filter(state=payload["state"])
    if role == Role.AUTHOR:
        qs = qs.filter(author=user)
    if role == Role.REVIEWER:
        qs = qs.exclude(author=user)
    links = ChapterObjective.objects.select_related("chapter", "objective").filter(
        chapter__edition=col.edition
    )
    batches = (
        col.batches.select_related("asset").annotate(total=Count("records")).order_by("-created_at")
    )
    docs = records(col).select_related("batch__asset").order_by("-batch__created_at", "position")
    if role == Role.REVIEWER:
        docs = docs.none()
        batches = batches.none()
    if payload.get("batch"):
        docs = docs.filter(batch_id=payload["batch"])
    if payload.get("kind"):
        docs = docs.filter(kind=payload["kind"])
    counts = {
        row["chapter_id"]: row["n"]
        for row in base.filter(
            kind="question",
            state="published",
            question__in=selectable_versions(edition=col.edition),
        )
        .values("chapter_id")
        .annotate(n=Count("family", distinct=True))
    }
    stats = {}
    for row in (
        base.filter(kind="question")
        .values("chapter_id", "objective__code", "state")
        .annotate(n=Count("family", distinct=True))
    ):
        stats.setdefault(row["chapter_id"], {}).setdefault(row["objective__code"], {})[
            row["state"]
        ] = row["n"]
    chapters = list(col.edition.chapters.all())
    n = len(chapters)
    demo = col.edition.book.origin == Origin.DEMO
    quota = (40 if demo else max(40, (10000 + n) // n)) if n else None
    return dict(
        page=index,
        total=max(qs.count(), docs.count(), batches.count()),
        tasks=[summary(i) for i in qs[start : start + 40]],
        mappings=[
            dict(
                id=x.pk,
                title=x.chapter.title + " · " + x.objective.code + " · " + x.objective.title,
            )
            for x in links
        ],
        sources=[
            dict(
                id=r.pk,
                kind=r.kind,
                position=r.position,
                path=r.batch.relative_path,
                label=r.payload.get("title") or r.payload.get("page_label") or str(r.position),
                released=r.batch.asset.status == AssetStatus.AVAILABLE,
            )
            for r in docs[start : start + 40]
        ],
        batches=[
            dict(
                id=b.pk,
                path=b.relative_path,
                state=b.state,
                count=b.total,
                errors=b.records.exclude(error="").count(),
                released=b.asset.status == AssetStatus.AVAILABLE,
            )
            for b in batches[start : start + 40]
        ],
        demo=demo,
        quota=quota,
        coverage=[
            dict(title=c.title, published=counts.get(c.pk, 0), objectives=stats.get(c.pk, {}))
            for c in chapters
        ],
    )


def action(user, col, op, data):
    role = staff(user).role
    if op == "panel":
        return panel(user, col, data)
    if op in {"item", "student"}:
        item = queue(col).get(pk=data["id"])
        require(records(col).filter(pk=item.source_id).exists())
        require(role != Role.AUTHOR or item.author_id == user.pk)
        return detail(user, item, op == "student")
    if op in {"simulate", "import", "retry", "release", "record", "report", "submit"}:
        staff(user, Role.ADMIN, Role.AUTHOR)
        if op == "submit":
            return detail(user, submit_item(user, col.id, data))
        if op == "record":
            record = records(col).get(pk=data["id"])
            return {**record.payload, "id": record.pk}
        if op in {"simulate", "import"}:
            encoded = data["file"]
            require(
                isinstance(encoded, str) and len(encoded) <= 2_000_000,
                "Use a importação local para arquivos maiores que 1,5 MB.",
            )
            raw = base64.b64decode(encoded, validate=True)
            require(len(raw) <= 1500000, "Use a importação local para arquivos maiores que 1,5 MB.")
            args = (user, col.id, data["path"], raw)
            if op == "simulate":
                counts = Counter()
                sample = []
                for row in simulate(*args):
                    counts[row.get("error") or row["kind"]] += 1
                    if len(sample) < 3:
                        sample.append(
                            (
                                row.get("body")
                                or row.get("data", {}).get("stem")
                                or row.get("error", "")
                            )[:300]
                        )
                return dict(counts=dict(counts), sample=sample)
            require(data.get("confirmed") is True)
            batch, _ = register(*args)
        else:
            batch = col.batches.get(pk=data["id"])
        if op == "report":
            return {
                "errors": list(batch.records.exclude(error="").values("position", "error")[:100]),
                "error": batch.error,
            }
        if op == "release":
            staff(user, Role.ADMIN)
            require(
                usable(col)
                and data.get("confirmed") is True
                and batch.state in ("ready", "partial")
                and batch.asset.status == AssetStatus.QUARANTINED
                and batch.asset.can_process
                and batch.asset.can_display
                and batch.asset.can_adapt
            )
            batch.asset.status = AssetStatus.AVAILABLE
            batch.asset.save(update_fields=["status"])
            return {"id": batch.pk}
        if batch.state not in {"ready", "partial"}:
            import_batch.delay(str(batch.pk))
        return {"id": batch.pk}
    item = decide(user, col.pk, data["id"], op, data)
    return detail(user, item)


class StudioView(APIView):
    @extend_schema(operation_id="studio_list", responses={200: StudioResponseSerializer, **ERRORS})
    def get(self, request):
        member = staff(request.user)
        return Response(
            {
                "result": {
                    "role": member.role,
                    "collections": [
                        {
                            "id": c.id,
                            "title": c.edition.book.title + " · " + str(c.edition.version),
                            "writable": bool(usable(c)),
                        }
                        for c in collections(request.user).select_related("edition__book")
                    ],
                }
            }
        )

    @extend_schema(
        operation_id="studio_command",
        request=StudioCommandSerializer,
        responses={200: StudioResponseSerializer, **ERRORS},
    )
    def post(self, request):
        staff(request.user)
        serializer = StudioCommandSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        try:
            col = collections(request.user).get(pk=d["collection"])
            result = action(request.user, col, d["action"], d.get("payload", {}))
        except ObjectDoesNotExist as exc:
            raise APIError(
                code="not_found", message="Registro indisponível.", status_code=404
            ) from exc
        except QuestionValidationError as exc:
            raise APIError(
                code="invalid_question",
                message="Confira a rubrica, a fonte e possíveis duplicatas.",
                status_code=400,
                fields=exc.errors,
            ) from exc
        except (
            KeyError,
            ValueError,
            TypeError,
            AttributeError,
            ValidationError,
            IntegrityError,
            csv.Error,
            sqlite3.Error,
            subprocess.SubprocessError,
        ) as exc:
            raise APIError(
                code="invalid_editorial_input",
                message="Confira a fonte e os dados editoriais.",
                status_code=400,
            ) from exc
        return Response({"result": result})
