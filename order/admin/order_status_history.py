from django.contrib import admin
from django.utils.html import format_html
from order.models import OrderStatusHistory

@admin.register(OrderStatusHistory)
class OrderStatusHistoryAdmin(admin.ModelAdmin):
    list_display = (
        "order_link", "status_transition", "status_badge", "changed_by_display",
        "changed_at", "has_notes"
    )
    list_filter = ("new_status", "previous_status", "changed_at")
    search_fields = ("order__id", "order__customer__name", "changed_by__username")
    readonly_fields = ("order", "previous_status", "new_status", "changed_at", "changed_by", "notes")
    ordering = ("-changed_at",)
    list_per_page = 25

    # -------------------------------
    # EXIBIÇÕES PERSONALIZADAS
    # -------------------------------

    @admin.display(description="Pedido")
    def order_link(self, obj):
        return format_html('<a href="/admin/orders/order/{}/change/">{}</a>', obj.order.id, obj.order)

    @admin.display(description="Transição")
    def status_transition(self, obj):
        old = obj.get_previous_status_display()
        new = obj.get_new_status_display()
        return f"{old} → {new}"

    @admin.display(description="Status", ordering="new_status")
    def status_badge(self, obj):
        return obj.status_badge

    @admin.display(description="Alterado por")
    def changed_by_display(self, obj):
        return obj.changed_by.get_full_name() if obj.changed_by else "Sistema"

    @admin.display(description="Observações")
    def has_notes(self, obj):
        if obj.notes:
            return format_html('<span style="color: #17a2b8;" title="{}">📝</span>', obj.notes)
        return "-"
