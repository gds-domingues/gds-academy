from django.urls import path
from drf_spectacular.utils import extend_schema
from rest_framework import serializers as s
from rest_framework.response import Response
from rest_framework.views import APIView

from modules.accounts.serializers import ERROR_RESPONSES, ErrorSerializer

from .cases import CASES
from .services import command, dashboard

ERRORS = {409: ErrorSerializer, **ERROR_RESPONSES}


class LabCommandSerializer(s.Serializer):
    action = s.ChoiceField(choices=["start", "choose", "finish", "open"])
    edition = s.UUIDField(required=False)
    scenario = s.ChoiceField(choices=list(CASES), required=False)
    variant = s.ChoiceField(choices=["confirm", "deny"], required=False)
    id = s.UUIDField(required=False)
    step = s.IntegerField(min_value=0, max_value=5, required=False)
    choice = s.IntegerField(min_value=0, max_value=1, required=False)
    revision = s.IntegerField(min_value=0, required=False)

    def validate(self, data):
        fields = {
            "start": {"edition", "scenario"},
            "choose": {"id", "revision", "step", "choice"},
            "finish": {"id", "revision"},
            "open": {"id"},
        }[data["action"]]
        if data.get("scenario") == "login":
            fields.add("variant")
        if missing := fields - data.keys():
            raise s.ValidationError(dict.fromkeys(missing, "Campo obrigatório."))
        if set(self.initial_data) - fields - {"action"}:
            raise s.ValidationError("Campo inesperado.")
        return data


class LabSerializer(s.Serializer):
    result = s.DictField()


class LabView(APIView):
    @extend_schema(operation_id="labs_home", responses={200: LabSerializer, **ERRORS})
    def get(self, request):
        return Response({"result": dashboard(request.user)})

    @extend_schema(
        operation_id="labs_command",
        request=LabCommandSerializer,
        responses={200: LabSerializer, **ERRORS},
    )
    def post(self, request):
        dto = LabCommandSerializer(data=request.data)
        dto.is_valid(raise_exception=True)
        return Response({"result": command(request.user, dto.validated_data)})


urlpatterns = [path("me/labs", LabView.as_view())]
