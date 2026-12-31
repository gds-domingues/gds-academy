from django.urls import path

from . import views
from .intelligence import IntelligenceView

urlpatterns = [
    path("me/intelligence", IntelligenceView.as_view()),
    path("me/xp", views.ledger),
    path("me/dashboard", views.DashboardView.as_view()),
    path("me/reviews", views.reviews),
    path("me/skills", views.skills),
    path("me/recommendations", views.recommendations),
]
