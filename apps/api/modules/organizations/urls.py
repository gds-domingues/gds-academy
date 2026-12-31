from django.urls import path
from drf_spectacular.utils import extend_schema
from rest_framework import serializers as s
from rest_framework.response import Response
from rest_framework.views import APIView

from modules.accounts.serializers import ERROR_RESPONSES, ErrorSerializer

from .services import command, dashboard

ERRORS = {409: ErrorSerializer, **ERROR_RESPONSES}


class OrganizationsCommandSerializer(s.Serializer):
    action = s.ChoiceField(
        choices=[
            "switch",
            "accept",
            "create",
            "group",
            "invite",
            "cancel",
            "remove",
            "assign",
            "withdraw",
            "enroll",
        ]
    )
    current = s.UUIDField()
    target = s.UUIDField(required=False)
    group = s.UUIDField(required=False)
    edition = s.UUIDField(required=False)
    due = s.DateField(required=False)
    name = s.CharField(max_length=80, required=False)
    token = s.CharField(max_length=90, required=False)

    def validate(self, data):
        fields = {
            "create": {"name"},
            "group": {"name"},
            "accept": {"token"},
            "invite": {"group"},
            "remove": {"target", "group"},
            "assign": {"edition", "due", "group"},
        }
        if missing := fields.get(data["action"], {"target"}) - data.keys():
            raise s.ValidationError(dict.fromkeys(missing, "Campo obrigatório."))
        return data


class OrganizationsSerializer(s.Serializer):
    result = s.DictField()


class OrganizationsView(APIView):
    @extend_schema(
        operation_id="organizations_home", responses={200: OrganizationsSerializer, **ERRORS}
    )
    def get(self, request):
        return Response({"result": dashboard(request.user)})

    @extend_schema(
        operation_id="organizations_command",
        request=OrganizationsCommandSerializer,
        responses={200: OrganizationsSerializer, **ERRORS},
    )
    def post(self, request):
        dto = OrganizationsCommandSerializer(data=request.data)
        dto.is_valid(raise_exception=True)
        return Response({"result": command(request.user, dto.validated_data)})


urlpatterns = [path("me/organizations", OrganizationsView.as_view())]
