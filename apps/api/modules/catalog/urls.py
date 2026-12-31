from __future__ import annotations

from django.urls import path

from .views import ChapterDetailView, CoursesView, EditionChaptersView, EnrollmentsView

app_name = "catalog"

urlpatterns = [
    path("courses", CoursesView.as_view(), name="courses"),
    path("enrollments", EnrollmentsView.as_view(), name="enrollments"),
    path("editions/<uuid:id>/chapters", EditionChaptersView.as_view(), name="edition-chapters"),
    path("chapters/<uuid:id>", ChapterDetailView.as_view(), name="chapter-detail"),
]
