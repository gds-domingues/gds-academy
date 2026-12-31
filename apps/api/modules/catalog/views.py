"""Endpoints de catálogo, matrícula, capítulos e objetivos."""

from __future__ import annotations

import uuid
from typing import Any, ClassVar

from django.db.models import Q
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from base.pagination import DefaultPagination
from modules.accounts.serializers import ERROR_RESPONSES
from modules.accounts.services import primary_membership

from . import services
from .serializers import (
    ChapterDetailSerializer,
    ChapterSummarySerializer,
    CourseSerializer,
    EnrollmentCreateSerializer,
    EnrollmentSerializer,
    PaginatedChaptersSerializer,
    PaginatedCoursesSerializer,
)

PAGINATION_PARAMETERS = [
    OpenApiParameter(name="page", type=OpenApiTypes.INT, location=OpenApiParameter.QUERY),
    OpenApiParameter(name="page_size", type=OpenApiTypes.INT, location=OpenApiParameter.QUERY),
]
ID_PARAMETER = [
    OpenApiParameter(name="id", type=OpenApiTypes.UUID, location=OpenApiParameter.PATH),
]


class CoursesView(APIView):
    """Lista cursos publicados e visíveis conforme origem e modo de demonstração."""

    permission_classes: ClassVar[list[type]] = [IsAuthenticated]

    @extend_schema(
        tags=["catalog"],
        operation_id="courses_list",
        parameters=PAGINATION_PARAMETERS,
        responses={status.HTTP_200_OK: PaginatedCoursesSerializer, **ERROR_RESPONSES},
    )
    def get(self, request: Request) -> Response:
        membership = primary_membership(request.user)
        queryset = (
            services.visible_courses()
            .filter(
                Q(course_editions__edition__collection__isnull=True)
                | Q(
                    course_editions__edition__collection__organization=membership.organization,
                    course_editions__edition__collection__can_process=True,
                    course_editions__edition__collection__can_adapt=True,
                    course_editions__edition__collection__can_display=True,
                )
            )
            .distinct()
            .order_by("title", "id")
        )
        paginator = DefaultPagination()
        page = paginator.paginate_queryset(queryset, request, view=self) or []
        courses: list[Any] = list(page)
        course_ids = [course.pk for course in courses]
        links = [
            link
            for link in services.visible_course_editions(course_ids).select_related(
                "edition__collection"
            )
            if services.edition_allowed(request.user, link.edition)
        ]
        editions_by_course: dict[uuid.UUID, list[Any]] = {}
        for link in links:
            editions_by_course.setdefault(link.course_id, []).append(link.edition)
        enrolled_ids = set(
            request.user.enrollments.filter(
                is_active=True,
                organization_id=membership.organization_id,
            ).values_list("edition_id", flat=True)
        )
        items = [
            {
                "id": course.pk,
                "slug": course.slug,
                "title": course.title,
                "description": course.description,
                "origin": course.origin,
                "editions": [
                    services.edition_payload(edition, enrolled=edition.pk in enrolled_ids)
                    for edition in editions_by_course.get(course.pk, [])
                ],
            }
            for course in courses
        ]
        serialized = CourseSerializer(items, many=True).data
        return paginator.get_paginated_response(list(serialized))


class EnrollmentsView(APIView):
    """Matrícula idempotente por conta e edição, sem confiar em escopo do cliente."""

    permission_classes: ClassVar[list[type]] = [IsAuthenticated]

    @extend_schema(
        tags=["catalog"],
        operation_id="enrollments_create",
        request=EnrollmentCreateSerializer,
        responses={
            status.HTTP_201_CREATED: EnrollmentSerializer,
            status.HTTP_200_OK: EnrollmentSerializer,
            **ERROR_RESPONSES,
        },
    )
    def post(self, request: Request) -> Response:
        serializer = EnrollmentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        edition_id = serializer.validated_data["edition"]
        enrollment, created = services.enroll(request.user, edition_id)
        payload = EnrollmentSerializer(services.enrollment_payload(enrollment)).data
        return Response(
            payload,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class EditionChaptersView(APIView):
    """Capítulos da edição matriculada, com estado de bloqueio por conta."""

    permission_classes: ClassVar[list[type]] = [IsAuthenticated]

    @extend_schema(
        tags=["catalog"],
        operation_id="edition_chapters_list",
        parameters=[*ID_PARAMETER, *PAGINATION_PARAMETERS],
        responses={status.HTTP_200_OK: PaginatedChaptersSerializer, **ERROR_RESPONSES},
    )
    def get(self, request: Request, id: uuid.UUID) -> Response:
        chapter_views = services.chapters_for_user(request.user, id)
        items = [
            services.chapter_summary_payload(item.chapter, unlocked=item.unlocked)
            for item in chapter_views
        ]
        paginator = DefaultPagination()
        page = paginator.paginate_queryset(items, request, view=self) or []
        serialized = ChapterSummarySerializer(list(page), many=True).data
        return paginator.get_paginated_response(list(serialized))


class ChapterDetailView(APIView):
    """Acesso direto ao capítulo; bloqueio e matrícula são verificados no servidor."""

    permission_classes: ClassVar[list[type]] = [IsAuthenticated]

    @extend_schema(
        tags=["catalog"],
        operation_id="chapters_retrieve",
        parameters=ID_PARAMETER,
        responses={status.HTTP_200_OK: ChapterDetailSerializer, **ERROR_RESPONSES},
    )
    def get(self, request: Request, id: uuid.UUID) -> Response:
        chapter = services.get_visible_chapter(id)
        services.require_chapter_access(request.user, chapter)
        payload = services.chapter_detail_payload(chapter)
        return Response(ChapterDetailSerializer(payload).data, status=status.HTTP_200_OK)
