from django.urls import path

from . import views

app_name = "portfolio"

urlpatterns = [
    path("", views.home, name="home"),
    path("contact/", views.contact_submit, name="contact"),
    path("resume/", views.resume_preview, name="resume_preview"),
    path("resume/download/", views.resume_download, name="resume_download"),
    path("healthz/", views.healthz, name="healthz"),
    path("wake/<slug:slug>/", views.project_wake, name="wake"),
]
