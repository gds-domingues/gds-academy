from drf_spectacular.utils import OpenApiParameter, extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from base.pagination import DefaultPagination
from modules.accounts.serializers import ERROR_RESPONSES
from modules.catalog.views import PAGINATION_PARAMETERS

from . import services


class FilterSerializer(serializers.Serializer):
    edition = serializers.UUIDField(required=False)


class HistorySerializer(serializers.Serializer):
    id = serializers.UUIDField()
    edition = serializers.UUIDField()
    chapter = serializers.UUIDField()
    title = serializers.CharField()
    finished_at = serializers.DateTimeField()
    earned = serializers.IntegerField()
    possible = serializers.IntegerField()
    perfect = serializers.IntegerField()
    passed = serializers.BooleanField()


class EvidenceSerializer(serializers.Serializer):
    edition = serializers.UUIDField()
    chapter = serializers.UUIDField()
    title = serializers.CharField()
    sample = serializers.IntegerField()
    mean = serializers.FloatField(allow_null=True)
    precision = serializers.FloatField(allow_null=True)
    perfect = serializers.IntegerField()
    state = serializers.CharField()
    confidence = serializers.DictField(child=serializers.IntegerField())
    blind_spots = serializers.IntegerField()
    trend = serializers.FloatField(allow_null=True)
    from_date = serializers.DateTimeField(allow_null=True)
    to_date = serializers.DateTimeField(allow_null=True)


class SkillSerializer(EvidenceSerializer):
    objective = serializers.UUIDField()
    code = serializers.CharField()


class RecommendationSerializer(SkillSerializer):
    reason = serializers.CharField()
    action = serializers.CharField()


class DashboardSerializer(serializers.Serializer):
    origin = serializers.CharField()
    xp = serializers.IntegerField()
    level = serializers.IntegerField()
    rank = serializers.CharField()
    remaining = serializers.IntegerField()
    attempts = serializers.IntegerField()
    passed = serializers.IntegerField()
    recent = HistorySerializer(many=True)
    chapters = EvidenceSerializer(many=True)


FILTER = OpenApiParameter(
    "edition", str, OpenApiParameter.QUERY, description="UUID da edição matriculada."
)


def get_scope(request):
    params = FilterSerializer(data=request.query_params)
    params.is_valid(raise_exception=True)
    return services.scope(request.user, **params.validated_data)


class DashboardView(APIView):
    @extend_schema(
        operation_id="me_dashboard",
        parameters=[FILTER],
        responses={200: DashboardSerializer, **ERROR_RESPONSES},
    )
    def get(self, request):
        membership, entries = get_scope(request)
        return Response(services.dashboard(request.user, membership, entries))


def collection(operation, dto, loader, serialize=None):
    page = inline_serializer(
        name="Paginated" + dto.__name__.removesuffix("Serializer"),
        fields={
            "count": serializers.IntegerField(),
            "next": serializers.URLField(allow_null=True),
            "previous": serializers.URLField(allow_null=True),
            "results": dto(many=True),
        },
    )

    class CollectionView(APIView):
        @extend_schema(
            operation_id=operation,
            parameters=[FILTER, *PAGINATION_PARAMETERS],
            responses={200: page, **ERROR_RESPONSES},
        )
        def get(self, request):
            _, entries = get_scope(request)
            pagination = DefaultPagination()
            records = pagination.paginate_queryset(loader(entries), request, view=self)
            return pagination.get_paginated_response(serialize(records) if serialize else records)

    return CollectionView.as_view()


reviews = collection(
    "me_reviews", HistorySerializer, services.graded_attempts, services.history_rows
)
skills = collection("me_skills", SkillSerializer, services.skills)
recommendations = collection(
    "me_recommendations", RecommendationSerializer, services.recommendations
)


class XPEntrySerializer(serializers.Serializer):
    rule = serializers.CharField()
    delta = serializers.IntegerField()
    version = serializers.IntegerField()
    created_at = serializers.DateTimeField()
    result_id = serializers.UUIDField(allow_null=True)


ledger = collection("me_xp", XPEntrySerializer, services.ledger)
