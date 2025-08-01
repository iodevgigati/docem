# production/urls.py
from django.urls import path
from production.views import print_production_document

app_name = "production"

urlpatterns = [
    path("order/<uuid:pk>/print/", print_production_document, name="production_order_print"),
]
