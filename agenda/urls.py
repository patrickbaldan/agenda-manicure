from django.urls import path

from . import views

app_name = "agenda"

urlpatterns = [
    path("agendar/<slug:slug>/", views.agendar, name="agendar"),
]