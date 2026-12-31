from django.urls import path

from . import views

urlpatterns = [
    path("session", views.SessionInfoView.as_view()),
    path("demo/enter", views.GuestView.as_view()),
    path("demo/reset", views.ResetView.as_view()),
    path("chapters/<uuid:id>/study", views.StudyView.as_view()),
    path("lessons/<uuid:id>", views.LessonView.as_view()),
    path("illustrations/<uuid:id>", views.IllustrationView.as_view()),
    path("progress/<uuid:id>", views.PositionView.as_view()),
    path("notes", views.NotesView.as_view()),
]
