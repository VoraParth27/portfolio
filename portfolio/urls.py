from django.urls import path

from . import views

app_name = "portfolio"

urlpatterns = [
    path("", views.home, name="home"),
    path("projects/<slug:slug>/", views.project_detail, name="project_detail"),
    path("contact/send/", views.contact_submit, name="contact_submit"),
    path("resume/download/", views.resume_download, name="resume_download"),
]
