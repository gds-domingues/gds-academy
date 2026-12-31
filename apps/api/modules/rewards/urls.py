from django.urls import path
from drf_spectacular.utils import extend_schema
from rest_framework import serializers as s
from rest_framework.response import Response
from rest_framework.views import APIView

from modules.accounts.serializers import ERROR_RESPONSES, ErrorSerializer

from .practice import MODES, play, summary


class PracticeCommandSerializer(s.Serializer):
    action = s.ChoiceField(choices=["start", "open", "answer", "abandon"])
    edition = s.UUIDField(required=False)
    mode = s.ChoiceField(choices=list(MODES), required=False)
    size = s.IntegerField(min_value=1, max_value=20, required=False)
    session = s.UUIDField(required=False)
    position = s.IntegerField(min_value=0, max_value=19, required=False)
    selected = s.UUIDField(required=False)

    def validate(self, data):
        required = {"start": {"edition", "mode"}, "answer": {"session", "position", "selected"}}
        if missing := required.get(data["action"], {"session"}) - data.keys():
            raise s.ValidationError(dict.fromkeys(missing, "Campo obrigatório."))
        return data


class TrainingSerializer(s.Serializer):
    result = s.DictField()


class TrainingView(APIView):
    @extend_schema(
        operation_id="practice_summary", responses={200: TrainingSerializer, **ERROR_RESPONSES}
    )
    def get(self, request):
        return Response({"result": summary(request.user)})

    @extend_schema(
        operation_id="practice_play",
        request=PracticeCommandSerializer,
        responses={200: TrainingSerializer, 409: ErrorSerializer, **ERROR_RESPONSES},
    )
    def post(self, request):
        command = PracticeCommandSerializer(data=request.data)
        command.is_valid(raise_exception=True)
        return Response({"result": play(request.user, command.validated_data)})


urlpatterns = [path("me/practice", TrainingView.as_view())]
