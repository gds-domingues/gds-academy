from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.urls import path
from drf_spectacular.utils import extend_schema
from rest_framework import serializers as s
from rest_framework.response import Response
from rest_framework.views import APIView

from modules.accounts.serializers import ERROR_RESPONSES, ErrorSerializer
from modules.insights.views import SkillSerializer

from .services import overview, update

REQUIRED = {
    "configure": ["zone", "target", "minutes", "rest", "focus"],
    "ignore": ["source"],
    "postpone": ["source", "resume"],
    "resume": [],
    "note": ["card", "cause"],
    "review": ["card", "revision", "selected", "rating"],
}


class MemoryCommandSerializer(s.Serializer):
    action = s.ChoiceField(choices=list(REQUIRED))
    zone = s.CharField(required=False, max_length=64)
    minutes = s.IntegerField(required=False, min_value=5, max_value=60)
    target = s.DateField(required=False)
    rest = s.ListField(child=s.IntegerField(min_value=0, max_value=6), max_length=6, required=False)
    focus = s.BooleanField(required=False)
    source = s.CharField(max_length=120, required=False)
    resume = s.DateField(required=False)
    card = s.UUIDField(required=False)
    cause = s.CharField(max_length=500, allow_blank=True, required=False)
    revision = s.IntegerField(min_value=0, required=False)
    rating = s.ChoiceField(choices=["again", "hard", "unsure", "sure"], required=False)
    selected = s.UUIDField(required=False)

    def validate_zone(self, value):
        try:
            ZoneInfo(value)
        except (ValueError, ZoneInfoNotFoundError) as exc:
            raise s.ValidationError("Fuso horário inválido.") from exc
        return value

    def validate(self, attrs):
        if missing := set(REQUIRED[attrs["action"]]) - attrs.keys():
            raise s.ValidationError(dict.fromkeys(missing, "Campo obrigatório."))
        return attrs


class RecallOptionSerializer(s.Serializer):
    id = s.UUIDField()
    text = s.CharField()


class RecallEntrySerializer(s.Serializer):
    day = s.DateField()
    credit = s.IntegerField()
    rating = s.CharField()
    due = s.DateField()


class MemoryCardSerializer(s.Serializer):
    id = s.UUIDField()
    chapter = s.UUIDField()
    objective = s.UUIDField()
    objective_title = s.CharField()
    version = s.IntegerField()
    stem = s.CharField()
    credit = s.IntegerField()
    confidence = s.IntegerField(allow_null=True)
    source = s.CharField()
    page = s.CharField(allow_null=True)
    selected = s.CharField(allow_null=True)
    rationale = s.CharField()
    ideal = s.CharField()
    why = s.CharField()
    explanation = s.CharField()
    options = RecallOptionSerializer(many=True)
    blind = s.BooleanField()
    uncertain = s.BooleanField()
    misses = s.IntegerField()
    cause = s.CharField()
    revision = s.IntegerField()
    due = s.DateField()
    history = RecallEntrySerializer(many=True)


class SkillProfileSerializer(SkillSerializer):
    studied = s.BooleanField()
    overdue = s.IntegerField()


class ActivitySerializer(s.Serializer):
    title = s.CharField()
    minutes = s.IntegerField()
    reason = s.CharField()


class SuggestionSerializer(ActivitySerializer):
    source = s.CharField()
    chapter = s.UUIDField()
    priority = s.IntegerField()
    date = s.DateField()


class StudyDaySerializer(s.Serializer):
    date = s.DateField()
    activities = ActivitySerializer(many=True)
    reserve_minutes = s.IntegerField()


class CalendarSerializer(s.Serializer):
    days = StudyDaySerializer(many=True)
    overflow_minutes = s.IntegerField()


class MemorySerializer(s.Serializer):
    today = s.DateField()
    zone = s.CharField()
    minutes = s.IntegerField()
    rest = s.ListField(child=s.IntegerField())
    target = s.DateField()
    focus = s.BooleanField()
    cards = MemoryCardSerializer(many=True)
    skills = SkillProfileSerializer(many=True)
    suggestions = SuggestionSerializer(many=True)
    pauses = s.DictField(child=s.DateField(allow_null=True))
    due = s.IntegerField()
    done = s.IntegerField()
    retention = s.FloatField(allow_null=True)
    coverage = s.FloatField(allow_null=True)
    calendar = CalendarSerializer()


class MemoryView(APIView):
    @extend_schema(
        operation_id="memory_overview", responses={200: MemorySerializer, **ERROR_RESPONSES}
    )
    def get(self, request):
        return Response(MemorySerializer(overview(request.user)).data)

    @extend_schema(
        operation_id="memory_update",
        request=MemoryCommandSerializer,
        responses={200: MemorySerializer, **ERROR_RESPONSES, 409: ErrorSerializer},
    )
    def post(self, request):
        command = MemoryCommandSerializer(data=request.data)
        command.is_valid(raise_exception=True)
        update(request.user, command.validated_data)
        return self.get(request)


urlpatterns = [path("me/memory", MemoryView.as_view())]
