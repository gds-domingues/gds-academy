from secrets import token_hex
from typing import ClassVar

from django.contrib.auth import login, logout
from django.core.files.storage import default_storage
from django.db import transaction
from django.http import FileResponse, HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from base.exceptions import APIError
from base.pagination import DefaultPagination
from modules.accounts.authentication import enforce_csrf
from modules.accounts.models import Organization, User
from modules.accounts.policies import demo_mode_enabled
from modules.accounts.serializers import ERROR_RESPONSES, ErrorSerializer, MeSerializer
from modules.accounts.services import build_me_payload
from modules.accounts.throttles import GuestThrottle
from modules.assessment.attempts.models import Attempt
from modules.assessment.attempts.services import conflict, lock_enrollment
from modules.catalog.models import Edition, Origin
from modules.catalog.services import (
    enroll,
    get_visible_chapter,
    not_found_error,
    require_chapter_access,
)
from modules.catalog.views import PAGINATION_PARAMETERS
from modules.content.demo import demo_asset_bytes
from modules.content.models import Lesson, LessonImage
from modules.content.services import (
    ContentValidationError,
    lesson_payload,
    lessons_for_chapter,
    validate_lesson_image_link,
)
from modules.rewards.models import XPEvent

from . import serializers as dto
from .models import Note, Reading

ERRORS = {**ERROR_RESPONSES, 409: ErrorSerializer}


class SessionInfoView(APIView):
    permission_classes: ClassVar[list] = [AllowAny]

    @extend_schema(
        operation_id="session_info", responses={200: dto.SessionInfoSerializer, **ERRORS}
    )
    def get(self, request):
        signed = request.user.is_authenticated
        return Response(
            {
                "demo": demo_mode_enabled(),
                "signed_in": signed,
                "guest": signed and request.session.get("guest_id") == str(request.user.pk),
            }
        )


class GuestView(APIView):
    permission_classes: ClassVar[list] = [AllowAny]
    throttle_classes: ClassVar[list] = [GuestThrottle]

    @extend_schema(operation_id="demo_enter", request=None, responses={201: MeSerializer, **ERRORS})
    @transaction.atomic
    def post(self, request):
        enforce_csrf(request)
        if not demo_mode_enabled() or request.user.is_authenticated:
            raise not_found_error()
        edition = Edition.objects.filter(
            book__slug="seguranca-mais-guia-demo",
            book__origin=Origin.DEMO,
            is_published=True,
            book__is_published=True,
        ).first()
        if edition is None:
            raise APIError(
                code="demo_missing",
                message="O lote de demonstração ainda não está disponível.",
                status_code=409,
            )
        user = User.objects.create_user("visitante_" + token_hex(12))
        enroll(user, edition.pk)
        login(request._request, user)
        request.session["guest_id"] = str(user.pk)
        return Response(MeSerializer(build_me_payload(user)).data, status=201)


class ResetView(APIView):
    @extend_schema(operation_id="demo_reset", request=None, responses={204: None, **ERRORS})
    @transaction.atomic
    def post(self, request):
        user = request.user
        if (
            not demo_mode_enabled()
            or request.session.get("guest_id") != str(user.pk)
            or user.has_usable_password()
        ):
            raise not_found_error()
        orgs = list(
            user.memberships.filter(organization__is_demo=True).values_list(
                "organization_id", flat=True
            )
        )
        if not orgs or user.memberships.filter(organization__is_demo=False).exists():
            raise not_found_error()
        logout(request._request)
        user.delete()
        Organization.objects.filter(pk__in=orgs, is_demo=True, memberships__isnull=True).delete()
        return Response(status=204)


def access(user, lesson_id, *, lock=False):
    lesson = Lesson.objects.select_related("chapter__edition__book").filter(pk=lesson_id).first()
    if not lesson or not lessons_for_chapter(lesson.chapter).filter(pk=lesson.pk).exists():
        raise not_found_error()
    enrollment = (
        lock_enrollment(user, lesson.chapter)
        if lock
        else require_chapter_access(user, lesson.chapter)
    )
    return lesson, enrollment


def position(row):
    return (
        {"position": row.position, "completed": row.completed, "revision": row.revision}
        if row
        else {"position": 1, "completed": False, "revision": 0}
    )


def check_position(lesson, number):
    if not lesson.sections.filter(position=number).exists():
        raise APIError(code="invalid_position", message="A seção não existe nesta lição.")


class StudyView(APIView):
    @extend_schema(operation_id="chapter_study", responses={200: dto.StudySerializer, **ERRORS})
    def get(self, request, id):
        chapter = get_visible_chapter(id)
        enrollment = require_chapter_access(request.user, chapter)
        lessons = list(lessons_for_chapter(chapter))
        reads = {
            row.lesson_id: row
            for row in Reading.objects.filter(enrollment=enrollment, lesson__in=lessons).order_by(
                "-updated_at"
            )
        }
        attempts = Attempt.objects.filter(
            enrollment=enrollment, chapter=chapter, mode="chapter"
        ).order_by("-started_at")
        data = {
            "lessons": [
                {
                    "id": lesson.pk,
                    "title": lesson.title,
                    "summary": lesson.summary,
                    "position": lesson.position,
                    "estimated_minutes": lesson.estimated_minutes,
                    "reading": position(reads.get(lesson.pk)),
                }
                for lesson in lessons
            ],
            "active": attempts.filter(status="in_progress").values_list("pk", flat=True).first(),
            "latest": attempts.filter(status="graded").values_list("pk", flat=True).first(),
            "resume": next((k for k, r in reads.items() if not r.completed), None),
            "passed": enrollment.chapter_progress.filter(
                chapter=chapter, passed_at__isnull=False
            ).exists(),
        }
        return Response(dto.StudySerializer(data).data)


class LessonView(APIView):
    @extend_schema(operation_id="lessons_retrieve", responses={200: dto.LessonSerializer, **ERRORS})
    def get(self, request, id):
        lesson, enrollment = access(request.user, id)
        row = Reading.objects.filter(lesson=lesson, enrollment=enrollment).first()
        return Response(
            dto.LessonSerializer({**lesson_payload(lesson), "reading": position(row)}).data
        )


class IllustrationView(APIView):
    @extend_schema(
        operation_id="lesson_illustration",
        responses={(200, "image/svg+xml"): OpenApiTypes.BINARY, **ERRORS},
    )
    def get(self, request, id):
        image = (
            LessonImage.objects.select_related("asset", "page", "section")
            .filter(pk=id)
            .first()
        )
        if not image:
            raise not_found_error()
        lesson, _ = access(request.user, image.lesson_id)
        image.lesson = lesson
        try:
            validate_lesson_image_link(image)
        except ContentValidationError as exc:
            raise not_found_error() from exc
        if hasattr(image.asset, "import_batch"):
            mime = {
                "png": "image/png",
                "jpg": "image/jpeg",
                "jpeg": "image/jpeg",
                "webp": "image/webp",
            }.get(image.asset.format)
            if not mime or image.asset.import_batch.state != "ready":
                raise not_found_error()
            response = FileResponse(
                default_storage.open(image.asset.storage_key, "rb"), content_type=mime
            )
        elif image.origin == Origin.DEMO:
            response = HttpResponse(demo_asset_bytes(image.asset), content_type="image/svg+xml")
        else:
            raise not_found_error()
        response["Content-Security-Policy"] = "default-src 'none'; sandbox"
        response["Cache-Control"] = "private, no-store"
        return response


class PositionView(APIView):
    @extend_schema(
        operation_id="reading_save",
        request=dto.PositionSerializer,
        responses={200: dto.PositionSerializer, **ERRORS},
    )
    @transaction.atomic
    def put(self, request, id):
        data = dto.PositionSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        lesson, enrollment = access(request.user, id, lock=True)
        values = data.validated_data
        check_position(lesson, values["position"])
        row, _ = Reading.objects.get_or_create(lesson=lesson, enrollment=enrollment)
        if row.revision != values["revision"]:
            raise conflict("A leitura mudou em outra aba. Recarregue a página.")
        row.position = values["position"]
        row.completed = row.completed or values["completed"]
        row.revision += 1
        row.save()
        if row.completed and (lesson.origin != Origin.DEMO or enrollment.organization.is_demo):
            XPEvent.objects.get_or_create(
                user=request.user,
                organization_id=enrollment.organization_id,
                origin=lesson.origin,
                rule="lesson",
                source=lesson.pk,
                defaults={"delta": 25, "reading": row},
            )
        return Response(position(row))


def note_data(row):
    return {
        "id": row.pk,
        "lesson": row.lesson_id,
        "text": row.text,
        "position": row.position,
        "created_at": row.created_at,
    }


class NotesView(APIView):
    @extend_schema(
        operation_id="notes_list",
        parameters=[
            *PAGINATION_PARAMETERS,
            OpenApiParameter("lesson", OpenApiTypes.UUID, required=True),
        ],
        responses={200: dto.NotesSerializer, **ERRORS},
    )
    def get(self, request):
        key = serializers.UUIDField().run_validation(request.query_params.get("lesson"))
        lesson, enrollment = access(request.user, key)
        page = DefaultPagination()
        rows = page.paginate_queryset(
            Note.objects.filter(lesson=lesson, enrollment=enrollment), request, view=self
        )
        return page.get_paginated_response([note_data(r) for r in rows])

    @extend_schema(
        operation_id="notes_create",
        request=dto.NoteCreateSerializer,
        responses={201: dto.NoteSerializer, **ERRORS},
    )
    @transaction.atomic
    def post(self, request):
        data = dto.NoteCreateSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        values = data.validated_data
        lesson, enrollment = access(request.user, values["lesson"], lock=True)
        check_position(lesson, values["position"])
        note = Note.objects.create(
            lesson=lesson, enrollment=enrollment, text=values["text"], position=values["position"]
        )
        return Response(note_data(note), status=201)
