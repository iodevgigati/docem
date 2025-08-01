# order/admin/inlines.py
from django.contrib import admin
from order.models import OrderItem, OrderStatusHistory

class OrderStatusHistoryInline(admin.TabularInline):
    model = OrderStatusHistory
    extra = 0
    can_delete = False
    readonly_fields = ("previous_status", "new_status", "changed_at", "changed_by", "notes")
    verbose_name = "Histórico de Status"
    verbose_name_plural = "🕓 Histórico de Status"
    ordering = ("-changed_at",)

    def has_add_permission(self, request, obj=None):
        return False


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 1  # começa com um campo vazio
    autocomplete_fields = ("product",)
    fields = (
        "product",
        "quantity",
        "unit_price_display_readonly",
        "total_price_display_readonly",
        "notes"
    )
    readonly_fields = (
        "unit_price_display_readonly",
        "total_price_display_readonly",
    )
    verbose_name = "Item do Pedido"
    verbose_name_plural = "🧁 Itens do Pedido"

    @admin.display(description="Preço Unitário")
    def unit_price_display_readonly(self, obj):
        return f"R$ {obj.unit_price:.2f}" if obj.unit_price else "-"

    @admin.display(description="Valor Total")
    def total_price_display_readonly(self, obj):
        return f"R$ {obj.total_price:.2f}" if obj.total_price else "-"
