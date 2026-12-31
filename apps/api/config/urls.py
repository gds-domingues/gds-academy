"""Rotas raiz: API versionada, admin e respostas estáveis para a API."""

from __future__ import annotations

from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("api/v1/", include("modules.tutor.urls")),
    path("api/v1/", include("modules.labs.urls")),
    path("api/v1/", include("modules.community.urls")),
    path("api/v1/", include("modules.organizations.urls")),
    path("api/v1/", include("modules.career.urls")),
    path("api/v1/", include("modules.exams.urls")),
    path("api/v1/", include("modules.rewards.urls")),
    path("api/v1/", include("modules.memory.urls")),
    path("api/v1/", include("modules.content.urls")),
    path("admin/", admin.site.urls),
    path("api/v1/", include("base.urls")),
    path("api/v1/", include("modules.accounts.urls")),
    path("api/v1/", include("modules.catalog.urls")),
    path("api/v1/", include("modules.learning.urls")),
    path("api/v1/", include("modules.insights.urls")),
    path("api/v1/", include("modules.assessment.grading.urls")),
    path("api/v1/", include("modules.assessment.attempts.urls")),
]

handler400 = "base.views.bad_request"
handler403 = "base.views.permission_denied"
handler404 = "base.views.not_found"
handler500 = "base.views.server_error"
