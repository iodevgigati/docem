# stock/views.py
from django.shortcuts import get_object_or_404, render
from stock.models import StockLocation

def print_label(request, pk):
    location = get_object_or_404(StockLocation, pk=pk)
    return render(request, "stock/qrcodeprint.html", {"location": location})

def bulk_print_labels(request):
    ids_param = request.GET.get("ids")
    ids = ids_param.split(",") if ids_param else []
    locations = StockLocation.objects.filter(pk__in=ids)

    return render(request, "stock/qrcodeprint_bulk.html", {"locations": locations})
