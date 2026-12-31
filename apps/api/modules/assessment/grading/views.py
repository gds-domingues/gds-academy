from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from modules.assessment.attempts.services import owned
from modules.assessment.attempts.views import ERRORS, AttemptSerializer, OptionSerializer

from .services import report, retry, submit


class SubmitSerializer(serializers.Serializer):
    confirm_blank = serializers.BooleanField(default=False)

    def to_internal_value(self, data):
        if (
            not isinstance(data, dict)
            or set(data) - {"confirm_blank"}
            or type(data.get("confirm_blank", False)) is not bool
        ):
            raise serializers.ValidationError(
                {"body": "Use apenas confirm_blank com valor booleano."}
            )
        return super().to_internal_value(data)


class GradedOptionSerializer(OptionSerializer):
    credit = serializers.IntegerField()
    rationale = serializers.CharField()


class ReferenceSerializer(serializers.Serializer):
    lesson = serializers.UUIDField(allow_null=True)
    anchor = serializers.CharField(allow_null=True)
    section = serializers.CharField()
    page = serializers.CharField()
    page_index = serializers.IntegerField(allow_null=True)


class GradedItemSerializer(serializers.Serializer):
    slot = serializers.IntegerField()
    stem = serializers.CharField()
    selected = serializers.UUIDField(allow_null=True)
    credit = serializers.IntegerField()
    explanation = serializers.CharField()
    source = ReferenceSerializer()
    options = GradedOptionSerializer(many=True)


class ResultSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    earned = serializers.IntegerField()
    possible = serializers.IntegerField()
    percent = serializers.FloatField()
    perfect_count = serializers.IntegerField()
    passed = serializers.BooleanField()
    completed = serializers.BooleanField()
    next_chapter = serializers.UUIDField(allow_null=True)
    items = GradedItemSerializer(many=True)
    next_action = serializers.CharField()


class SubmitView(APIView):
    @extend_schema(
        operation_id="attempts_submit",
        parameters=[
            OpenApiParameter("Idempotency-Key", str, OpenApiParameter.HEADER, required=True)
        ],
        request=SubmitSerializer,
        responses={200: ResultSerializer, **ERRORS},
    )
    def post(self, request, id):
        serializer = SubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        return Response(
            submit(
                request.user,
                id,
                request.headers.get("Idempotency-Key"),
                **serializer.validated_data,
            )
        )


class ResultView(APIView):
    @extend_schema(operation_id="attempts_result", responses={200: ResultSerializer, **ERRORS})
    def get(self, request, id):
        from modules.exams.guards import require_study

        attempt = owned(request.user, id)
        require_study(attempt.enrollment)
        return Response(report(attempt))


class RetryView(APIView):
    @extend_schema(
        operation_id="attempts_retry",
        request=None,
        responses={200: AttemptSerializer, 201: AttemptSerializer, **ERRORS},
    )
    def post(self, request, id):
        data, created = retry(request.user, id)
        return Response(data, status=201 if created else 200)
