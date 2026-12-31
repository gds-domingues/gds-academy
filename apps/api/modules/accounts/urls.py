from __future__ import annotations

from django.urls import path

from .views import CsrfView, LoginView, LogoutView, MeView

app_name = "accounts"

urlpatterns = [
    path("auth/csrf", CsrfView.as_view(), name="auth-csrf"),
    path("auth/login", LoginView.as_view(), name="auth-login"),
    path("auth/logout", LogoutView.as_view(), name="auth-logout"),
    path("me", MeView.as_view(), name="me"),
]
