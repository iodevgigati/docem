# orders/models/order_status_history.py

import uuid
from django.db import models
from django.conf import settings
from django.utils.timezone import now
from django.utils.html import format_html
from order.models.order import OrderStatus


class OrderStatusHistory(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    order = models.ForeignKey(
        "order.Order",
        on_delete=models.CASCADE,
        related_name="status_history",
        verbose_name="Pedido"
    )

    previous_status = models.CharField(
        "Status Anterior",
        max_length=50,
        blank=True,
        null=True,
        choices=OrderStatus.choices
    )

    new_status = models.CharField(
        "Novo Status",
        max_length=50,
        choices=OrderStatus.choices
    )

    changed_at = models.DateTimeField("Data da Mudança", default=now)

    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True, blank=True,
        on_delete=models.SET_NULL,
        verbose_name="Alterado por",
        related_name="order_status_changes"
    )

    notes = models.TextField("Observações", blank=True)

    class Meta:
        verbose_name = "Histórico de Status"
        verbose_name_plural = "Históricos de Status"
        ordering = ["-changed_at"]

    def __str__(self):
        return f"{self.order} → {self.get_new_status_display()} em {self.changed_at.strftime('%d/%m %H:%M')}"

    # --------------------------
    # MÉTODOS AUXILIARES
    # --------------------------

    def get_previous_status_display(self):
        if self.previous_status:
            return OrderStatus(self.previous_status).label
        return "Indefinido"

    def get_new_status_display(self):
        return OrderStatus(self.new_status).label

    def was_reverted(self):
        return self.previous_status and self.new_status == self.previous_status

    @property
    def status_badge(self):
        """Badge HTML colorida para exibir o novo status"""
        color_map = {
            OrderStatus.NEW: "#6c757d",
            OrderStatus.CONFIRMED: "#17a2b8",
            OrderStatus.SCHEDULED: "#007bff",
            OrderStatus.IN_PRODUCTION: "#fd7e14",
            OrderStatus.READY: "#ffc107",
            OrderStatus.OUT_FOR_DELIVERY: "#20c997",
            OrderStatus.DELIVERED: "#28a745",
            OrderStatus.COMPLETED: "#343a40",
            OrderStatus.CANCELED: "#dc3545",
            OrderStatus.REFUNDED: "#6610f2",
        }
        color = color_map.get(self.new_status, "#999999")
        label = self.get_new_status_display()
        return format_html(
            '<span class="badge" style="background-color:{}; color:white;">{}</span>',
            color, label
        )

    @property
    def tooltip(self):
        return f"{self.get_previous_status_display()} → {self.get_new_status_display()} por {self.changed_by or 'Sistema'} em {self.changed_at.strftime('%d/%m %H:%M')}"
