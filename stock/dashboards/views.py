from datetime import timedelta
from collections import Counter
from django.utils import timezone
from django.shortcuts import render
from django.db.models import Count
from django.contrib.admin.views.decorators import staff_member_required
from stock.models import StockItem, StockMovement, StockLocation
from datetime import datetime

@staff_member_required
def stock_dashboard_view(request):
    # Datas auxiliares para filtros
    today = timezone.now().date()
    seven_days = today + timedelta(days=7)
    fifteen_days_ago = today - timedelta(days=15)
    last_30_days = timezone.now() - timedelta(days=30)

    # ---------------------------
    # MÉTRICAS GERAIS DO ESTOQUE
    # ---------------------------
    total_items = StockItem.objects.only("id").count()
    total_active = StockItem.objects.filter(is_expired=False).count()
    total_expired = StockItem.objects.filter(is_expired=True).count()
    expiring_soon = StockItem.objects.filter(supply_batch__expiration_date__range=(today, seven_days)).count()
    idle_items = StockItem.objects.filter(updated_at__lt=fifteen_days_ago).count()
    critical_locations = StockLocation.objects.filter(has_expired_items=True).count()
    recent_movements = StockMovement.objects.filter(date__gte=timezone.now() - timedelta(days=1)).count()

    context = {
        # Cards de métricas
        "total_items": total_items,
        "total_items_variation_text": f"{total_items} total",
        "total_items_variation_positive": True,

        "valid_items": total_active,
        "valid_variation_text": f"{total_active} ok",
        "valid_variation_positive": True,

        "total_expired": total_expired,
        "expired_variation_text": f"{total_expired} vencido",
        "expired_variation_positive": False,

        "expiring_soon": expiring_soon,
        "expiring_variation_text": f"{expiring_soon} expiram logo",
        "expiring_soon_variation_positive": False,

        "idle_items": idle_items,
        "idle_variation_text": f"{idle_items} sem uso",
        "idle_variation_positive": False,

        "critical_locations": critical_locations,
        "critical_locations_variation_text": f"{critical_locations} locais",
        "critical_locations_variation_positive": False,

        "recent_movements": recent_movements,
        "movement_variation_text": f"{recent_movements} movs",
        "movement_variation_positive": True,
    }

    # --------------------------------------
    # GIRO POR ITEM (últimos 30 dias)
    # --------------------------------------
    turnover_counter = Counter()
    for movement in StockMovement.objects.filter(date__gte=last_30_days).select_related("stock_item"):
        if movement.stock_item:
            turnover_counter[movement.stock_item.object_name] += 1
    context["turnover_labels"] = list(turnover_counter.keys())
    context["turnover_data"] = list(turnover_counter.values())

    # --------------------------------------
    # STATUS DO ESTOQUE (doughnut)
    # --------------------------------------
    status_counter = Counter()
    for item in StockItem.objects.all():
        status_counter[item.stock_status] += 1
    context["stock_status_labels"] = list(status_counter.keys())
    context["stock_status_data"] = list(status_counter.values())
    context["stock_status_colors"] = ["#28a745", "#ffc107", "#dc3545", "#6c757d"]

    # --------------------------------------
    # LINHA DO TEMPO DE EXPIRAÇÃO
    # --------------------------------------
    timeline_counter = Counter()
    for item in StockItem.objects.filter(supply_batch__expiration_date__isnull=False):
        expiration = item.expiration_date
        if expiration:
            label = expiration.strftime("%d %b %Y")
            timeline_counter[label] += 1
    context["timeline_labels"] = list(timeline_counter.keys())
    context["timeline_data"] = list(timeline_counter.values())
    context["timeline_colors"] = ["#007bff"] * len(timeline_counter)

    # --------------------------------------
    # DISTRIBUIÇÃO POR CATEGORIA DE INSUMO
    # --------------------------------------
    category_counter = Counter()
    for item in StockItem.objects.select_related("supply_batch", "supply_batch__supply_item"):
        if item.supply_batch and item.supply_batch.supply_item:
            category = item.supply_batch.supply_item.get_category_display()
            category_counter[category] += 1
        else:
            category_counter["Indefinido"] += 1
    context["category_labels"] = list(category_counter.keys())
    context["category_data"] = list(category_counter.values())
    context["category_colors"] = ["#6f42c1", "#20c997", "#ffc107", "#fd7e14", "#0dcaf0", "#6610f2", "#adb5bd"][:len(category_counter)]

    # --------------------------------------
    # DISTRIBUIÇÃO POR LOCAL DE ARMAZENAMENTO
    # --------------------------------------
    location_counter = Counter()
    for item in StockItem.objects.select_related("location"):
        location = item.location.name if item.location else "Sem Local"
        location_counter[location] += 1
    context["location_labels"] = list(location_counter.keys())
    context["location_data"] = list(location_counter.values())
    context["location_colors"] = ["#17a2b8", "#007bff", "#dc3545", "#28a745", "#6c757d", "#ffc107", "#20c997"][:len(location_counter)]

    # --------------------------------------
    # MOVIMENTAÇÕES POR DATA (últimos 30 dias)
    # --------------------------------------
    movement_by_date = Counter()
    units_by_date = Counter()

    for mov in StockMovement.objects.filter(date__gte=last_30_days):
        label = mov.date.strftime("%d %b %Y")  # igual timeline
        movement_by_date[label] += 1
        units_by_date[label] += mov.quantity or 0

    # Organizar por data
    ordered_labels = sorted(movement_by_date.keys(), key=lambda x: datetime.strptime(x, "%d %b %Y"))

    context["movement_labels"] = ordered_labels
    context["movement_data"] = [movement_by_date[label] for label in ordered_labels]
    context["movement_sizes"] = [units_by_date[label] for label in ordered_labels]
    context["movement_colors"] = ["#0d6efd"] * len(ordered_labels)
    context["movement_title"] = "Linha do Tempo de Movimentações"
    context["movement_chart_id"] = "movementTimelineChart"

    # Marcas no tempo
    context["today_label"] = today.strftime("%d %b %Y")
    context["minus7_label"] = (today - timedelta(days=7)).strftime("%d %b %Y")
    context["minus15_label"] = (today - timedelta(days=15)).strftime("%d %b %Y")

    return render(request, "admin/stock/dashboard.html", context)

    
