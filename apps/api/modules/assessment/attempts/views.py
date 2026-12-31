from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView

from modules.accounts.serializers import ERROR_RESPONSES, ErrorSerializer

from . import services

ERRORS = {**ERROR_RESPONSES, 409: ErrorSerializer, 422: ErrorSerializer}


class OptionSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    text = serializers.CharField()


class AnswerSerializer(serializers.Serializer):
    active_seconds = serializers.IntegerField(
        required=False, write_only=True, min_value=0, max_value=120
    )
    selected = serializers.UUIDField(allow_null=True)
    revision = serializers.IntegerField(min_value=0)
    confidence = serializers.IntegerField(
        required=False, allow_null=True, min_value=0, max_value=100
    )
    flagged = serializers.BooleanField(required=False)

    def to_internal_value(self, data):
        if not isinstance(data, dict) or set(data) - set(self.fields):
            raise serializers.ValidationError({"body": "Informe apenas os campos da resposta."})
        for key in ("revision", "confidence", "active_seconds"):
            if key in data and data[key] is not None and type(data[key]) is not int:
                raise serializers.ValidationError({key: "Use um número inteiro."})
        if "flagged" in data and type(data["flagged"]) is not bool:
            raise serializers.ValidationError({"flagged": "Use verdadeiro ou falso."})
        if data.get("selected") is not None and not isinstance(data["selected"], str):
            raise serializers.ValidationError({"selected": "Seleção inválida."})
        return super().to_internal_value(data)


class AttemptItemSerializer(AnswerSerializer):
    slot = serializers.IntegerField()
    stem = serializers.CharField()
    options = OptionSerializer(many=True)


class AttemptSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    status = serializers.CharField()
    items = AttemptItemSerializer(many=True)
    repeated = serializers.IntegerField()
    limited_pool = serializers.BooleanField()


class StartView(APIView):
    @extend_schema(
        operation_id="attempts_start",
        request=None,
        responses={200: AttemptSerializer, 201: AttemptSerializer, **ERRORS},
    )
    def post(self, request, id):
        data, created = services.start(request.user, id)
        return Response(data, status=201 if created else 200)


class AttemptView(APIView):
    @extend_schema(operation_id="attempts_retrieve", responses={200: AttemptSerializer, **ERRORS})
    def get(self, request, id):
        return Response(services.payload(services.owned(request.user, id)))


class AnswerView(APIView):
    @extend_schema(
        operation_id="attempts_save_answer",
        request=AnswerSerializer,
        responses={200: AttemptItemSerializer, **ERRORS},
    )
    def put(self, request, id, slot):
        answer = AnswerSerializer(data=request.data)
        answer.is_valid(raise_exception=True)
        return Response(services.save(request.user, id, slot, answer.validated_data))
