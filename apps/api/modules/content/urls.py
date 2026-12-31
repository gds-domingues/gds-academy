from django.urls import path

from .studio import StudioView

urlpatterns = [path("studio", StudioView.as_view())]
