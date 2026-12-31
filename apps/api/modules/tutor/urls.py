from django.urls import path
from drf_spectacular.utils import extend_schema
from rest_framework import serializers as s
from rest_framework.response import Response
from rest_framework.views import APIView

from modules.accounts.serializers import ERROR_RESPONSES, ErrorSerializer

from .adapter import MODES, PROFILES
from .services import command, dashboard

ERRORS = {409: ErrorSerializer, **ERROR_RESPONSES}


class TutorCommandSerializer(s.Serializer):
    action = s.ChoiceField(choices=["ask", "cancel", "contest", "forget"])
    edition = s.UUIDField(required=False)
    id = s.UUIDField(required=False)
    request_id = s.UUIDField(required=False)
    query = s.CharField(max_length=500, required=False)
    explanation = s.CharField(max_length=2000, required=False, allow_blank=True)
    mode = s.ChoiceField(choices=list(MODES), required=False)
    profile = s.ChoiceField(choices=list(PROFILES), required=False)
    consent = s.BooleanField(required=False)

    def validate(self, data):
        fields = {
            "ask": {"edition", "request_id", "mode", "profile", "query"},
            "cancel": {"request_id"},
        }
        if missing := fields.get(data["action"], {"id"}) - data.keys():
            raise s.ValidationError(dict.fromkeys(missing, "Campo obrigatório."))
        if data.get("mode") in {"teach", "feynman"} and not data.get("explanation"):
            raise s.ValidationError("Inclua sua explicação.")
        return data


class TutorSerializer(s.Serializer):
    result = s.DictField()


class TutorView(APIView):
    @extend_schema(operation_id="tutor_home", responses={200: TutorSerializer, **ERRORS})
    def get(self, request):
        return Response({"result": dashboard(request.user)})

    @extend_schema(
        operation_id="tutor_command",
        request=TutorCommandSerializer,
        responses={200: TutorSerializer, **ERRORS},
    )
    def post(self, request):
        dto = TutorCommandSerializer(data=request.data)
        dto.is_valid(raise_exception=True)
        return Response({"result": command(request.user, dto.validated_data)})


urlpatterns = [path("me/tutor", TutorView.as_view())]
