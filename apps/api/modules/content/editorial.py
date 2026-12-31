"""Transições do Studio. O registro da fonte e os pareceres nunca vêm do aluno."""

import re
import secrets

from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.db.models import Max

from base.exceptions import APIError
from modules.accounts.models import Role
from modules.accounts.services import primary_membership
from modules.catalog.models import ChapterObjective, Origin
from modules.imports.models import Collection, Record
from modules.questions.models import Difficulty, QuestionFamily, ReviewOutcome
from modules.questions.services import (
    create_question_version,
    publish_version,
    record_review,
    retire_version,
    submit_for_review,
)

from .models import AssetStatus, EditorialDecision, EditorialItem, Lesson, LessonSection
from .services import asset_is_usable, link_lesson_image


def require(value, message="Esta operação não está disponível nesta etapa."):
    if not value:
        raise APIError(code="studio_conflict", message=message, status_code=409)


def staff(user, *roles):
    member = primary_membership(user)
    if not user.is_active or member.role not in (roles or (Role.ADMIN, Role.AUTHOR, Role.REVIEWER)):
        raise PermissionDenied
    return member


def collections(user):
    org = staff(user).organization
    return Collection.objects.filter(
        organization=org,
        can_process=True,
        edition__book__origin=Origin.DEMO if org.is_demo else Origin.PRODUCTION,
    ).exclude(reference="")


def usable(col):
    return col.can_process and col.can_adapt and col.can_display and col.reference.strip()


def records(col):
    return Record.objects.filter(
        batch__collection=col,
        batch__state__in=["ready", "partial"],
        batch__asset__can_process=True,
        error="",
    ).exclude(batch__asset__status=AssetStatus.BLOCKED)


def source_record(col, pk, kinds):
    r = records(col).select_related("batch__asset").get(pk=pk, kind__in=kinds)
    asset = r.batch.asset
    require(
        usable(col)
        and asset.edition_id == col.edition_id
        and asset.can_adapt
        and asset.can_display,
        "Confira as permissões de processamento, adaptação e exibição.",
    )
    return r


def text(data, key, size=5000):
    value = data.get(key)
    require(
        isinstance(value, str) and 0 < len(value.strip()) <= size and "\x00" not in value,
        "Confira os campos obrigatórios e o tamanho do texto.",
    )
    return value.strip()


def timeline(item, user, action, note=""):
    EditorialDecision.objects.create(item=item, actor=user, action=action, note=note)


def queue(col):
    return EditorialItem.objects.filter(source__batch__collection=col, chapter__edition=col.edition)


@transaction.atomic
def submit_item(user, collection_id, data):
    staff(user, Role.AUTHOR, Role.ADMIN)
    col = collections(user).select_for_update().get(pk=collection_id)
    src = source_record(col, data["source"], ["section", "page"])
    link = ChapterObjective.objects.select_related("chapter", "objective").get(
        pk=data["map"], chapter__edition=col.edition, objective__origin=col.edition.book.origin
    )
    require(data.get("checked") is True, "Confirme o vínculo entre o material e o objetivo.")
    require(data["kind"] in ("lesson", "question"))
    item = EditorialItem(
        source=src, chapter=link.chapter, objective=link.objective, kind=data["kind"], author=user
    )
    if data.get("previous"):
        prior = (
            queue(col)
            .select_for_update()
            .get(pk=data["previous"], kind=item.kind, chapter=item.chapter)
        )
        require(
            prior.author_id == user.id and prior.state in {"rejected", "published", "withdrawn"}
        )
        require(not queue(col).filter(family=prior.family, revision__gt=prior.revision).exists())
        item.family = prior.family
        item.revision = prior.revision + 1
    if item.kind == "lesson":
        item.content = {"title": text(data, "title", 200), "body": text(data, "body", 50000)}
        if data.get("image"):
            item.image = source_record(col, data["image"], ["image"])
            item.content["alt"] = text(data, "alt", 300)
    else:
        options = data["options"]
        require(isinstance(options, list) and len(options) == 5)
        options = [
            {
                "id": str(i + 1),
                "text": text(o, "text", 1500),
                "rationale": text(o, "rationale", 2500),
                "score": o["score"],
            }
            for i, o in enumerate(options)
        ]
        secrets.SystemRandom().shuffle(options)
        require(data["difficulty"] in Difficulty.values)
        item.content = {
            "stem": text(data, "stem"),
            "options": options,
            "difficulty": data["difficulty"],
            "explanation": text(data, "explanation"),
        }
        asset = src.batch.asset
        require(asset_is_usable(asset), "O editor precisa conferir e liberar a fonte.")
        family, _ = QuestionFamily.objects.get_or_create(
            chapter=item.chapter, code=item.family.hex, defaults={"origin": col.edition.book.origin}
        )
        section = (src.payload.get("title") or f"Página {src.position}")[:200]
        item.question = create_question_version(
            family=family,
            external_id=item.family.hex,
            version_number=item.revision,
            difficulty=data["difficulty"],
            objective=item.objective,
            language=col.edition.language,
            stem=item.content["stem"],
            explanation=item.content["explanation"],
            choices=options,
            source_asset=asset,
            source_page_index=src.payload.get("page_index"),
            source_page_label=src.payload.get("page_label") or "",
            source_section=section,
            author=user,
            batch=str(src.batch_id),
        )
        submit_for_review(item.question)
    item.save()
    timeline(item, user, "submit")
    return item


def lesson_body(item):
    """Recupera a hierarquia das notas antigas sem incorporar texto da fonte."""
    body = item.content["body"]
    source = item.source.payload
    if "first_line" not in source or source.get("candidate"):
        return body
    original = source["body"]
    if source["first_line"] == 1:
        original = re.sub(r"\A---\r?\n.*?\n---[ \t]*(?:\r?\n|$)", "", original, flags=re.S)
    original = re.sub(
        r"!?\[\[([^\]\n]+)\]\]",
        lambda m: m[1].split("|")[-1] if "|" in m[1] else "",
        original,
    )
    original = re.sub(r"</?(?:strong|b|i|em|u|mark|span)(?: [^>]*)?>", "", original).strip()
    # Só reinserir os marcadores se cada linha coincidir com o texto editorial.
    lines = body.splitlines(keepends=True)
    originals = original.splitlines(keepends=True)
    if len(lines) != len(originals):
        return body
    result = []
    for line, raw in zip(lines, originals, strict=True):
        marker = re.match(r"^#{1,6}[ \t]+", raw)
        if line == raw:
            result.append(line)
        elif marker and raw[marker.end() :] == line:
            result.append(marker[0] + line)
        else:
            return body
    return "".join(result)


def publish_lesson(item):
    origin = item.chapter.edition.book.origin
    position = Lesson.objects.filter(chapter=item.chapter).aggregate(n=Max("position"))["n"] or 0
    lesson = Lesson.objects.create(
        chapter=item.chapter,
        position=position + 1,
        origin=origin,
        slug=item.id.hex,
        title=item.content["title"],
    )
    section = LessonSection.objects.create(
        lesson=lesson,
        position=1,
        anchor=item.id.hex,
        title=item.content["title"],
        body=lesson_body(item),
    )
    if item.image_id:
        link_lesson_image(
            lesson=lesson,
            section=section,
            asset=item.image.batch.asset,
            alt_text=item.content["alt"],
        )
    item.lesson = lesson


def withdraw(item, user):
    if item.question_id:
        retire_version(item.question, actor=user)
    elif item.lesson_id:
        item.lesson.is_published = False
        item.lesson.save(update_fields=["is_published"])
    item.state = "withdrawn"
    item.save(update_fields=["state"])


@transaction.atomic
def decide(user, collection_id, pk, action, data):
    member = staff(user, Role.REVIEWER, Role.ADMIN)
    col = collections(user).select_for_update().get(pk=collection_id)
    item = queue(col).select_for_update().get(pk=pk)
    admin = member.role == Role.ADMIN
    if action == "withdraw":
        require(admin and item.state == "published")
        withdraw(item, user)
        timeline(item, user, action, text(data, "note"))
        return item
    require(item.author_id != user.id, "O autor não pode decidir sobre o próprio item.")
    source_record(col, item.source_id, ["section", "page"])
    if item.image_id:
        source_record(col, item.image_id, ["image"])
    note = ""
    if action == "rank":
        require(member.role == Role.REVIEWER, "Classificação reservada ao revisor independente.")
        require(item.state == "review" and item.reviewer_id is None)
        values = data.get("ranking", [])
        if item.kind == "question":
            require(
                isinstance(values, list)
                and all(type(v) is int for v in values)
                and sorted(values) == [0, 20, 50, 75, 100],
                "Utilize cada crédito uma única vez.",
            )
        else:
            require(values == [])
        item.reviewer = user
        item.ranking = values
        item.state = (
            "compared"
            if values == [o["score"] for o in item.content.get("options", [])]
            else "disputed"
        )
    elif action in {"approve", "reject", "arbitrate"}:
        note = text(data, "note")
        if action == "arbitrate":
            require(admin and item.state == "disputed" and item.reviewer_id != user.pk)
        else:
            require(
                (item.reviewer_id == user.pk or (admin and action == "reject"))
                and (item.state == "compared" or (item.state == "disputed" and action == "reject"))
            )
        if item.question_id:
            record_review(
                item.question,
                ReviewOutcome.REJECTED if action == "reject" else ReviewOutcome.APPROVED,
                reviewer=user,
                note=note,
            )
        item.state = "rejected" if action == "reject" else "approved"
    elif action == "publish":
        require(admin and item.state == "approved" and data.get("confirmed") is True)
        require(
            asset_is_usable(item.source.batch.asset)
            and (not item.image_id or asset_is_usable(item.image.batch.asset))
        )
        require(not queue(col).filter(family=item.family, revision__gt=item.revision).exists())
        for old in queue(col).select_for_update().filter(family=item.family, state="published"):
            withdraw(old, user)
            timeline(old, user, "replace", str(item.id))
        if item.question_id:
            publish_version(item.question, publisher=user)
        else:
            publish_lesson(item)
        item.state = "published"
    else:
        raise ValueError
    item.save()
    timeline(item, user, action, note)
    return item
