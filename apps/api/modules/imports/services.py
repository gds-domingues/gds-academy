"""Inventário e retomada de importações sem publicação automática."""

import csv
import hashlib
import sqlite3
import subprocess
import uuid

from django.core.exceptions import PermissionDenied
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.db import transaction

from modules.accounts.models import Role
from modules.accounts.services import primary_membership
from modules.catalog.models import Origin
from modules.content.models import Asset, AssetPage, AssetStatus, RightsScope

from .documents import safe_path
from .models import Batch, Collection, Record
from .readers import LIMIT, kind, preview


def authorize(user, collection):
    member = primary_membership(user)
    if (
        not user.is_active
        or member.organization_id != collection.organization_id
        or member.role not in {Role.ADMIN, Role.AUTHOR}
        or member.organization.is_demo != (collection.edition.book.origin == Origin.DEMO)
        or not collection.can_process
        or not collection.reference.strip()
    ):
        raise PermissionDenied("Obra ou permissão de processamento indisponível.")


def simulate(user, collection_id, path, data):
    collection = Collection.objects.get(pk=collection_id)
    authorize(user, collection)
    yield from preview(safe_path(path), data)


@transaction.atomic
def register(user, collection_id, path, data):
    collection = Collection.objects.select_for_update().get(pk=collection_id)
    authorize(user, collection)
    path = safe_path(path)
    source = kind(path, data)
    digest = hashlib.sha256(data).hexdigest()
    existing = Batch.objects.filter(
        collection=collection, relative_path=path, digest=digest
    ).first()
    if existing:
        return existing, False
    uid = uuid.uuid4()
    storage = default_storage.save(
        f"inventory/{collection.organization_id}/{uid.hex}", ContentFile(data)
    )
    try:
        asset = Asset.objects.create(
            edition=collection.edition,
            external_id=uid.hex,
            title=path[-150:],
            origin=collection.edition.book.origin,
            kind=source,
            format=path.rsplit(".", 1)[1].lower(),
            size_bytes=len(data),
            sha256=digest,
            storage_key=storage,
            batch=str(uid),
            rights=RightsScope.LICENSED
            if collection.edition.book.origin == Origin.PRODUCTION
            else RightsScope.ORIGINAL,
            can_process=True,
            can_adapt=collection.can_adapt,
            can_display=collection.can_display,
        )
        return Batch.objects.create(
            id=uid,
            collection=collection,
            author=user,
            asset=asset,
            relative_path=path,
            digest=digest,
        ), True
    except Exception:
        default_storage.delete(storage)
        raise


def checked(uid, lock=False):
    queryset = Batch.objects.select_for_update() if lock else Batch.objects
    batch = queryset.get(pk=uid)
    authorize(batch.author, batch.collection)
    if batch.asset.status == AssetStatus.BLOCKED or not batch.asset.can_process:
        raise PermissionDenied
    return batch


@transaction.atomic
def store(uid, row):
    batch = checked(uid, True)
    pos = row["position"]
    if batch.records.filter(position=pos).exists():
        return
    error = row.get("error", "")
    fingerprint = row.get("fingerprint", "")
    if fingerprint:
        Collection.objects.select_for_update().get(pk=batch.collection_id)
        prior = Record.objects.filter(batch__collection=batch.collection, kind="question", error="")
        data = row["data"]
        if (
            prior.filter(fingerprint=fingerprint).exists()
            or prior.filter(
                payload__data__external_id=data["external_id"],
                payload__data__version=data["version"],
            ).exists()
        ):
            error = "duplicate"
    Record.objects.create(
        batch=batch,
        position=pos,
        kind=row.get("kind", "invalid"),
        error=error,
        state="quarantined" if error else "draft",
        fingerprint=fingerprint,
        payload=row,
    )
    if row.get("kind") == "page":
        AssetPage.objects.get_or_create(
            asset=batch.asset,
            physical_index=row["page_index"],
            defaults={"printed_label": (row["page_label"] or "")[:40]},
        )


def ingest(uid):
    batch = checked(uid)
    if batch.state in {"ready", "partial"}:
        return batch.state
    Batch.objects.filter(pk=uid).update(state="processing", error="")
    try:
        with default_storage.open(batch.asset.storage_key, "rb") as fp:
            data = fp.read(LIMIT + 1)
        if hashlib.sha256(data).hexdigest() != batch.digest:
            raise ValueError("checksum")
        for row in preview(batch.relative_path, data):
            store(uid, row)
        with transaction.atomic():
            batch = checked(uid, True)
            batch.state = "partial" if batch.records.exclude(error="").exists() else "ready"
            batch.error = ""
            batch.save(update_fields=["state", "error", "updated_at"])
        return batch.state
    except (ValueError, sqlite3.Error, csv.Error, subprocess.SubprocessError, OSError):
        Batch.objects.filter(pk=uid, state="processing").update(
            state="quarantined", error="invalid_source"
        )
        return "quarantined"


def linked_assets(record):
    """Vincula uma referência somente à ocorrência inequívoca da mesma coleção."""
    result = []
    for ref in record.payload.get("links", []):
        target = record.batch.collection.batches.filter(
            relative_path=ref["path"], state__in=["ready", "partial"], asset__can_process=True
        ).exclude(asset__status=AssetStatus.BLOCKED)
        ids = list(target.values_list("asset_id", flat=True)[:2])
        result.append({**ref, "asset": str(ids[0]) if len(ids) == 1 else None})
    return result
