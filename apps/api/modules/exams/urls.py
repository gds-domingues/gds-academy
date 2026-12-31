from django.urls import path
from drf_spectacular.utils import extend_schema
from rest_framework import serializers as s
from rest_framework.response import Response
from rest_framework.views import APIView

from modules.accounts.serializers import ERROR_RESPONSES, ErrorSerializer

from .services import command, dashboard


class SimulationCommandSerializer(s.Serializer):
    action = s.ChoiceField(choices=["start", "open", "save", "finish"])
    edition = s.UUIDField(required=False)
    id = s.UUIDField(required=False)
    blueprint = s.CharField(required=False, max_length=30)
    revision = s.IntegerField(required=False, min_value=0)
    position = s.IntegerField(required=False, min_value=0)
    choices = s.ListField(child=s.UUIDField(), max_length=10, required=False)
    flagged = s.BooleanField(required=False)

    def validate(self, data):
        fields = {
            "start": {"edition", "blueprint"},
            "open": {"id"},
            "finish": {"id", "revision"},
            "save": {"id", "revision", "position", "choices", "flagged"},
        }
        if missing := fields[data["action"]] - data.keys():
            raise s.ValidationError(dict.fromkeys(missing, "Campo obrigatório."))
        return data


class SimulationSerializer(s.Serializer):
    result = s.DictField()


class ExamsView(APIView):
    @extend_schema(
        operation_id="exams_home", responses={200: SimulationSerializer, **ERROR_RESPONSES}
    )
    def get(self, request):
        return Response({"result": dashboard(request.user)})

    @extend_schema(
        operation_id="exams_execute",
        request=SimulationCommandSerializer,
        responses={200: SimulationSerializer, 409: ErrorSerializer, **ERROR_RESPONSES},
    )
    def post(self, request):
        dto = SimulationCommandSerializer(data=request.data)
        dto.is_valid(raise_exception=True)
        return Response({"result": command(request.user, dto.validated_data)})


urlpatterns = [path("me/exams", ExamsView.as_view())]
