from django.urls import path
from drf_spectacular.utils import extend_schema
from rest_framework import serializers as s
from rest_framework.response import Response
from rest_framework.views import APIView

from modules.accounts.serializers import ERROR_RESPONSES, ErrorSerializer

from .services import command, dashboard

ERRORS = {409: ErrorSerializer, **ERROR_RESPONSES}


class CommunityCommandSerializer(s.Serializer):
    action = s.ChoiceField(
        choices=[
            "view",
            "join",
            "leave",
            "rank",
            "unrank",
            "play",
            "mute",
            "unmute",
            "report",
            "dismiss",
            "suspend",
            "reinstate",
        ]
    )
    edition = s.UUIDField()
    room = s.UUIDField()
    season = s.CharField(max_length=7)
    consent = s.BooleanField(required=False)
    target = s.UUIDField(required=False)
    reason = s.ChoiceField(choices=["abuse", "spam", "conduct"], required=False)
    stage = s.IntegerField(min_value=0, max_value=2, required=False)
    choice = s.IntegerField(min_value=0, max_value=1, required=False)

    def validate(self, data):
        a = data["action"]
        if a in {"join", "rank"} and data.get("consent") is not True:
            raise s.ValidationError("Confirme a participação voluntária.")
        fields = {"play": {"choice", "stage"}, "report": {"target", "reason"}}
        if a in {"mute", "unmute", "dismiss", "suspend", "reinstate"}:
            fields[a] = {"target"}
        if missing := fields.get(a, set()) - data.keys():
            raise s.ValidationError(dict.fromkeys(missing, "Campo obrigatório."))
        return data


class CommunitySerializer(s.Serializer):
    result = s.DictField()


class CommunityView(APIView):
    @extend_schema(operation_id="community_home", responses={200: CommunitySerializer, **ERRORS})
    def get(self, request):
        return Response({"result": dashboard(request.user)})

    @extend_schema(
        operation_id="community_command",
        request=CommunityCommandSerializer,
        responses={200: CommunitySerializer, **ERRORS},
    )
    def post(self, request):
        dto = CommunityCommandSerializer(data=request.data)
        dto.is_valid(raise_exception=True)
        return Response({"result": command(request.user, dto.validated_data)})


urlpatterns = [path("me/community", CommunityView.as_view())]
