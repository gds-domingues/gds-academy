"""Administração do catálogo e das matrículas."""

from __future__ import annotations

from django.contrib import admin

from .models import (
    Book,
    Chapter,
    ChapterObjective,
    ChapterUnlock,
    Course,
    CourseEdition,
    Edition,
    Enrollment,
    Objective,
)


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ("title", "slug", "origin", "is_published")
    list_filter = ("origin", "is_published")
    search_fields = ("title", "slug")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ("title", "slug", "origin", "is_published")
    list_filter = ("origin", "is_published")
    search_fields = ("title", "slug")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(Edition)
class EditionAdmin(admin.ModelAdmin):
    list_display = ("book", "version", "language", "is_published")
    list_filter = ("is_published", "language")
    search_fields = ("book__title", "title")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(CourseEdition)
class CourseEditionAdmin(admin.ModelAdmin):
    list_display = ("course", "edition", "position")
    readonly_fields = ("id",)


@admin.register(Chapter)
class ChapterAdmin(admin.ModelAdmin):
    list_display = ("edition", "position", "title", "is_published")
    list_filter = ("is_published",)
    search_fields = ("title",)
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(Objective)
class ObjectiveAdmin(admin.ModelAdmin):
    list_display = ("code", "title", "origin")
    list_filter = ("origin",)
    search_fields = ("code", "title")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(ChapterObjective)
class ChapterObjectiveAdmin(admin.ModelAdmin):
    list_display = ("chapter", "objective", "position")
    readonly_fields = ("id",)


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ("user", "edition", "organization", "is_active", "created_at")
    list_filter = ("is_active",)
    search_fields = ("user__username", "edition__book__title")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(ChapterUnlock)
class ChapterUnlockAdmin(admin.ModelAdmin):
    list_display = ("enrollment", "chapter", "unlocked_at")
    readonly_fields = ("id", "unlocked_at")
