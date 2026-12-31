from typing import ClassVar

from django.urls import path
from drf_spectacular.utils import extend_schema
from rest_framework import serializers as s
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from modules.accounts.serializers import ERROR_RESPONSES, ErrorSerializer
from modules.accounts.throttles import VerifyThrottle

from .services import command, dashboard, verify

ERRORS = {409: ErrorSerializer, **ERROR_RESPONSES}


class CareerCommandSerializer(s.Serializer):
    action = s.ChoiceField(choices=["preview", "issue", "revoke"])
    edition = s.UUIDField(required=False)
    lab = s.UUIDField(required=False)
    id = s.UUIDField(required=False)
    name = s.CharField(required=False, max_length=90)
    preview = s.CharField(required=False, max_length=10000)
    consent = s.BooleanField(required=False)

    def validate(self, data):
        action = data["action"]
        need = {"id"} if action == "revoke" else {"edition"}
        if action == "issue":
            need.add("preview")
            if data.get("consent") is not True:
                raise s.ValidationError("Confirme o compartilhamento dos campos da prévia.")
        if missing := need - data.keys():
            raise s.ValidationError(dict.fromkeys(missing, "Campo obrigatório."))
        return data


class CareerSerializer(s.Serializer):
    result = s.DictField()


class VerificationSerializer(s.Serializer):
    code = s.UUIDField()


class CareerView(APIView):
    @extend_schema(operation_id="career_home", responses={200: CareerSerializer, **ERRORS})
    def get(self, request):
        return Response({"result": dashboard(request.user)})

    @extend_schema(
        operation_id="career_command",
        request=CareerCommandSerializer,
        responses={200: CareerSerializer, **ERRORS},
    )
    def post(self, request):
        dto = CareerCommandSerializer(data=request.data)
        dto.is_valid(raise_exception=True)
        return Response({"result": command(request.user, dto.validated_data)})


class VerifyView(APIView):
    throttle_classes: ClassVar[list[type]] = [VerifyThrottle]
    authentication_classes: ClassVar[list[type]] = []
    permission_classes: ClassVar[list[type]] = [AllowAny]

    @extend_schema(
        operation_id="verify_grant",
        request=VerificationSerializer,
        responses={200: CareerSerializer, **ERRORS},
    )
    def post(self, request):
        dto = VerificationSerializer(data=request.data)
        dto.is_valid(raise_exception=True)
        return Response(
            {"result": verify(dto.validated_data["code"])}, headers={"Cache-Control": "no-store"}
        )


urlpatterns = [path("me/career", CareerView.as_view()), path("verify", VerifyView.as_view())]
