"""Administração do banco de questões e pareceres editoriais."""

from __future__ import annotations

from django.contrib import admin
from django.http import HttpRequest

from .models import QuestionChoice, QuestionFamily, QuestionReview, QuestionVersion


class EditorialAdmin(admin.ModelAdmin):
    """Preserva o histórico. Mutações editoriais passam pelos serviços transacionais."""

    def has_add_permission(self, request: HttpRequest) -> bool:
        return False

    def has_change_permission(self, request: HttpRequest, obj: object = None) -> bool:
        return False

    def has_delete_permission(self, request: HttpRequest, obj: object = None) -> bool:
        return False


@admin.register(QuestionFamily)
class QuestionFamilyAdmin(EditorialAdmin):
    list_display = ("code", "chapter", "origin")
    list_filter = ("origin",)
    search_fields = ("code", "chapter__title")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(QuestionVersion)
class QuestionVersionAdmin(EditorialAdmin):
    list_display = ("external_id", "family", "edition", "difficulty", "state", "origin", "version")
    list_filter = ("state", "difficulty", "origin", "language")
    search_fields = ("external_id", "stem")
    readonly_fields = ("id", "created_at", "updated_at", "published_at")


@admin.register(QuestionChoice)
class QuestionChoiceAdmin(EditorialAdmin):
    list_display = ("version", "opaque_id", "score", "position")
    list_filter = ("score",)
    readonly_fields = ("id", "created_at")


@admin.register(QuestionReview)
class QuestionReviewAdmin(EditorialAdmin):
    list_display = ("version", "outcome", "reviewer", "created_at")
    list_filter = ("outcome",)
    readonly_fields = ("id", "created_at")
