from django.urls import path
from . import views

app_name = "showcase"

urlpatterns = [
    path("", views.index, name="index"),
    path("sobre/", views.about, name="about"),
    path("contato/", views.contact, name="contact"),
]
