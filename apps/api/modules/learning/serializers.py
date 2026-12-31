from rest_framework import serializers


class SectionSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    position = serializers.IntegerField()
    anchor = serializers.CharField()
    title = serializers.CharField()
    body = serializers.CharField()


class ImageSerializer(serializers.Serializer):
    id = serializers.UUIDField()
    position = serializers.IntegerField()
    section_anchor = serializers.CharField(allow_null=True)
    alt_text = serializers.CharField()
    caption = serializers.CharField()
    page_index = serializers.IntegerField(allow_null=True)


class PositionSerializer(serializers.Serializer):
    position = serializers.IntegerField(min_value=1)
    completed = serializers.BooleanField()
    revision = serializers.IntegerField(min_value=0)


class LessonSummarySerializer(serializers.Serializer):
    id = serializers.UUIDField()
    title = serializers.CharField()
    summary = serializers.CharField()
    estimated_minutes = serializers.IntegerField()
    position = serializers.IntegerField()
    reading = PositionSerializer()


class LessonSerializer(LessonSummarySerializer):
    chapter_id = serializers.UUIDField()
    sections = SectionSerializer(many=True)
    images = ImageSerializer(many=True)


class StudySerializer(serializers.Serializer):
    lessons = LessonSummarySerializer(many=True)
    active = serializers.UUIDField(allow_null=True)
    latest = serializers.UUIDField(allow_null=True)
    resume = serializers.UUIDField(allow_null=True)
    passed = serializers.BooleanField()


class NoteCreateSerializer(serializers.Serializer):
    lesson = serializers.UUIDField()
    position = serializers.IntegerField(min_value=1)
    text = serializers.CharField(max_length=4000)


class NoteSerializer(NoteCreateSerializer):
    id = serializers.UUIDField()
    created_at = serializers.DateTimeField()


class NotesSerializer(serializers.Serializer):
    count = serializers.IntegerField()
    next = serializers.URLField(allow_null=True)
    previous = serializers.URLField(allow_null=True)
    results = NoteSerializer(many=True)


class SessionInfoSerializer(serializers.Serializer):
    demo = serializers.BooleanField()
    guest = serializers.BooleanField()
    signed_in = serializers.BooleanField()
