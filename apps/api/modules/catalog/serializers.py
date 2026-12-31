"""DTOs tipados do catálogo, matrículas, capítulos e objetivos."""

from __future__ import annotations

from rest_framework import serializers

from .models import Origin


class BookRefSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    slug = serializers.CharField(read_only=True)
    title = serializers.CharField(read_only=True)
    origin = serializers.ChoiceField(choices=Origin.choices, read_only=True)


class EditionSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    book = BookRefSerializer(read_only=True)
    version = serializers.IntegerField(read_only=True)
    language = serializers.CharField(read_only=True)
    title = serializers.CharField(read_only=True)
    origin = serializers.ChoiceField(choices=Origin.choices, read_only=True)
    enrolled = serializers.BooleanField(read_only=True)


class CourseSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    slug = serializers.CharField(read_only=True)
    title = serializers.CharField(read_only=True)
    description = serializers.CharField(read_only=True, allow_blank=True)
    origin = serializers.ChoiceField(choices=Origin.choices, read_only=True)
    editions = EditionSerializer(many=True, read_only=True)


class PaginatedCoursesSerializer(serializers.Serializer):
    count = serializers.IntegerField(read_only=True)
    next = serializers.URLField(read_only=True, allow_null=True)
    previous = serializers.URLField(read_only=True, allow_null=True)
    results = CourseSerializer(many=True, read_only=True)


class EnrollmentCreateSerializer(serializers.Serializer):
    edition = serializers.UUIDField(help_text="UUID da edição publicada.")


class EnrollmentSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    active = serializers.BooleanField(read_only=True)
    created_at = serializers.DateTimeField(read_only=True)
    edition = EditionSerializer(read_only=True)


class ObjectiveSerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    code = serializers.CharField(read_only=True)
    title = serializers.CharField(read_only=True)
    description = serializers.CharField(read_only=True, allow_blank=True)


class ChapterSummarySerializer(serializers.Serializer):
    id = serializers.UUIDField(read_only=True)
    position = serializers.IntegerField(read_only=True)
    title = serializers.CharField(read_only=True)
    summary = serializers.CharField(read_only=True, allow_blank=True)
    locked = serializers.BooleanField(read_only=True)
    accessible = serializers.BooleanField(read_only=True)
    objectives = ObjectiveSerializer(many=True, read_only=True)


class PaginatedChaptersSerializer(serializers.Serializer):
    count = serializers.IntegerField(read_only=True)
    next = serializers.URLField(read_only=True, allow_null=True)
    previous = serializers.URLField(read_only=True, allow_null=True)
    results = ChapterSummarySerializer(many=True, read_only=True)


class ChapterDetailSerializer(ChapterSummarySerializer):
    edition_id = serializers.UUIDField(read_only=True)
    book = BookRefSerializer(read_only=True)
    origin = serializers.ChoiceField(choices=Origin.choices, read_only=True)
