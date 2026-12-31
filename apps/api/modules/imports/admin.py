"""Somente o operador local cadastra uma obra autorizada."""

from django.contrib import admin

from .models import Collection


@admin.register(Collection)
class CollectionAdmin(admin.ModelAdmin):
    list_display = ("edition", "organization", "can_process", "can_adapt", "can_display")
    readonly_fields = ("id", "created_at", "created_by")

    def get_readonly_fields(self, request, obj=None):
        if obj:
            return (*self.readonly_fields, "edition", "organization")
        return self.readonly_fields

    def save_model(self, request, obj, form, change):
        if not change:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

    def has_delete_permission(self, request, obj=None):
        return False

    def has_module_permission(self, request):
        return request.user.is_superuser

    def has_view_permission(self, request, obj=None):
        return request.user.is_superuser

    def has_add_permission(self, request):
        return request.user.is_superuser

    def has_change_permission(self, request, obj=None):
        return request.user.is_superuser
