"""Administração do inventário e das lições."""

from __future__ import annotations

from django.contrib import admin

from .models import Asset, AssetPage, Lesson, LessonImage, LessonSection


@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = ("external_id", "title", "edition", "kind", "origin", "status", "batch")
    list_filter = ("origin", "status", "kind", "rights")
    search_fields = ("external_id", "title")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(AssetPage)
class AssetPageAdmin(admin.ModelAdmin):
    list_display = ("asset", "physical_index", "printed_label", "section", "chapter")
    search_fields = ("asset__external_id", "section")
    readonly_fields = ("id", "created_at")


@admin.register(Lesson)
class LessonAdmin(admin.ModelAdmin):
    list_display = ("title", "chapter", "position", "origin", "is_published")
    list_filter = ("origin", "is_published")
    search_fields = ("title", "slug")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(LessonSection)
class LessonSectionAdmin(admin.ModelAdmin):
    list_display = ("title", "lesson", "position", "anchor")
    search_fields = ("title", "anchor")
    readonly_fields = ("id", "created_at", "updated_at")


@admin.register(LessonImage)
class LessonImageAdmin(admin.ModelAdmin):
    list_display = ("lesson", "section", "asset", "page", "position", "origin")
    list_filter = ("origin",)
    readonly_fields = ("id", "created_at", "updated_at")
