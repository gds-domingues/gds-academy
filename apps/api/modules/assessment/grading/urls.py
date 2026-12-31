from django.urls import path

from .views import ResultView, RetryView, SubmitView

urlpatterns = [
    path("attempts/<uuid:id>/submit", SubmitView.as_view()),
    path("attempts/<uuid:id>/result", ResultView.as_view()),
    path("attempts/<uuid:id>/retry", RetryView.as_view()),
]
