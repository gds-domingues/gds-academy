from django.urls import path

from .views import AnswerView, AttemptView, StartView

urlpatterns = [
    path("chapters/<uuid:id>/attempts", StartView.as_view()),
    path("attempts/<uuid:id>", AttemptView.as_view()),
    path("attempts/<uuid:id>/answers/<int:slot>", AnswerView.as_view()),
]
