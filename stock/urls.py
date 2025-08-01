from django.urls import path
from stock.views import print_label, print_label, bulk_print_labels

app_name = "stock"

urlpatterns = [
    path("location/<uuid:pk>/label/", print_label, name="stock_location_print_label"),
    path("location/labels/print/", bulk_print_labels, name="stock_location_bulk_print"), 
]
