from django.contrib import admin
from django.utils.html import format_html
from django.utils import timezone
from order.models import Order
from order.models.order import OrderStatus, Order
from .inlines import OrderStatusHistoryInline, OrderItemInline
from datetime import datetime, timedelta 
from django.urls import reverse




# ------------------------------
# Filtro personalizado de status
# ------------------------------
class StatusFilter(admin.SimpleListFilter):
    title = "Status Estratégico"
    parameter_name = "status"

    def lookups(self, request, model_admin):
        return OrderStatus.choices

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(status=self.value())
        return queryset



# ------------------------------
# Filtro de datas estratégicas
# ------------------------------
class OrderDateFilter(admin.SimpleListFilter):
    title = "Data de Criação"
    parameter_name = "date_range"

    def lookups(self, request, model_admin):
        return [
            ('today', 'Criados Hoje'),
            ('week', 'Esta Semana'),
            ('month', 'Este Mês'),
        ]

    def queryset(self, request, queryset):
        now = timezone.now().date()
        if self.value() == 'today':
            return queryset.filter(created_at__date=now)
        elif self.value() == 'week':
            start = now - timedelta(days=now.weekday())
            end = start + timedelta(days=6)
            return queryset.filter(created_at__date__range=(start, end))
        elif self.value() == 'month':
            return queryset.filter(created_at__month=now.month, created_at__year=now.year)
        return queryset

class DeliveryLateFilter(admin.SimpleListFilter):
    title = "🚨 Entregas Vencidas"
    parameter_name = "delivery_late"

    def lookups(self, request, model_admin):
        return [("yes", "Somente Vencidas")]

    def queryset(self, request, queryset):
        if self.value() == "yes":
            today = timezone.now().date()
            return queryset.filter(
                scheduled_date__lt=today
            ).exclude(status__in=[
                OrderStatus.DELIVERED,
                OrderStatus.COMPLETED,
                OrderStatus.CANCELED,
                OrderStatus.REFUNDED
            ])
        return queryset

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    inlines = [OrderItemInline, OrderStatusHistoryInline]
    list_display = (
    "id", "customer", "order_type", "status_badge", "delivery_icon",
    "total_items", "total_net", "payment_method", "agendamento_completo", "urgencia_horario_agendado",
    "is_paid_display", "created_at", "ver_status"
    )

    list_display_links = ("id", "customer")
    list_filter = ("order_type", "payment_method", "delivery_method", StatusFilter, OrderDateFilter, DeliveryLateFilter)
    search_fields = ("id", "customer__name", "coupon_code", "internal_notes", "observations")
    readonly_fields = (
        "total_net", "total_gross", "created_at", "updated_at",
        "confirmed_at", "delivered_at", "canceled_at", "last_status_changed_at"
    )
    autocomplete_fields = ("customer", "responsible", "confirmed_by", "canceled_by")
    actions = ["marcar_como_confirmado", "marcar_como_entregue"]
    ordering = ("-created_at",)
    list_per_page = 25


    fieldsets = (
        ("🧾 Identificação", {
            "fields": ("customer", "order_type", "status", "coupon_code", "campaign", "origin")
        }),
        ("📦 Entrega", {
            "fields": ("delivery_method", "scheduled_date", "scheduled_time", "delivery_address")
        }),
        ("💰 Pagamento", {
            "fields": ("payment_method", "payment_details", "total_gross", "discount", "total_net", "paid_value")
        }),
        ("🧠 Notas e Observações", {
            "fields": ("internal_notes", "observations")
        }),
        ("👤 Responsáveis", {
            "fields": ("responsible", "confirmed_by", "canceled_by")
        }),
        ("🕓 Auditoria", {
            "fields": ("created_at", "updated_at", "confirmed_at", "delivered_at", "canceled_at", "last_status_changed_at")
        }),
    )

    # --------------------------
    # Colunas visuais e badges
    # --------------------------
    @admin.display(description="Status", ordering="status")
    def status_badge(self, obj):
        color = {
            OrderStatus.NEW: "#6c757d",
            OrderStatus.CONFIRMED: "#17a2b8",
            OrderStatus.SCHEDULED: "#ffc107",
            OrderStatus.IN_PRODUCTION: "#fd7e14",
            OrderStatus.READY: "#20c997",
            OrderStatus.OUT_FOR_DELIVERY: "#6610f2",
            OrderStatus.DELIVERED: "#28a745",
            OrderStatus.COMPLETED: "#007bff",
            OrderStatus.CANCELED: "#dc3545",
            OrderStatus.REFUNDED: "#343a40",
        }.get(obj.status, "#6c757d")
        return format_html(
            '<span style="color:white;background-color:{};padding:2px 8px;border-radius:10px;">{}</span>',
            color, obj.get_status_display()
        )
  

    @admin.display(description="🕓 Histórico")
    def ver_status(self, obj):
        if not obj.pk:
            return "-"
        url = reverse("admin:orders_orderstatushistory_changelist") + f"?order__id__exact={obj.id}"
        return format_html(
            '<a class="button" style="background:#007bff;color:white;padding:4px 8px;border-radius:6px;text-decoration:none;" href="{}">Ver</a>',
            url
        )


    @admin.display(description="Itens")
    def total_items(self, obj):
        return obj.items.count()  # <-- ERRO AQUI SE o obj ainda não foi salvo

    @admin.display(description="Pago?")
    def is_paid_display(self, obj):
        return "✅" if obj.is_paid else "❌"
    
    @admin.display(description="📅 Agendado")
    def agendado_para(self, obj):
        if obj.scheduled_date and obj.scheduled_time:
            return f"{obj.scheduled_date.strftime('%d/%m')} às {obj.scheduled_time.strftime('%H:%M')}"
        return "-"


    @admin.display(description="Entrega")
    def delivery_icon(self, obj):
        icon = {
            DeliveryMethod.PICKUP: "📦",
            DeliveryMethod.MOTOBOY: "🏍️",
            DeliveryMethod.DRIVER: "🚗",
            DeliveryMethod.THIRD_PARTY: "🚚",
        }.get(obj.delivery_method, "❓")
        return icon
    
    @admin.display(description="⏰ Urgência")
    def urgencia_horario_agendado(self, obj):
        if not obj.scheduled_time or not obj.scheduled_date:
            return "❔"

        agora = timezone.now()
        horario_agendado = datetime.combine(obj.scheduled_date, obj.scheduled_time)
        horario_agendado = timezone.make_aware(horario_agendado)

        if horario_agendado < agora:
           return format_html('<span title="Atrasado (já passou do horário)">⏰🔴</span>')
        elif horario_agendado < agora + timedelta(hours=1):
            return format_html('<span title="Urgente">⏰🟠</span>')
        else:
            return format_html('<span title="Sem urgência">⏰🟢</span>')
    
    @admin.display(description="⏳ Criado há")
    def tempo_desde_criacao(self, obj):
        delta = timezone.now() - obj.created_at
        horas = int(delta.total_seconds() // 3600)
        return f"{horas}h"
    
    @admin.display(description="👤 Responsável")
    def responsavel_display(self, obj):
        return obj.responsible.get_short_name() if obj.responsible else "-"

    
    @admin.display(description="📆 Agendamento")
    def agendamento_completo(self, obj):
        if not obj.scheduled_date:
            return "-"

        hoje = timezone.now().date()
        badge = ""

        if obj.scheduled_date == hoje:
            badge += "⚠️ Hoje<br>"

        if obj.scheduled_time:
            horario_agendado = timezone.make_aware(datetime.combine(obj.scheduled_date, obj.scheduled_time))
            agora = timezone.now()
            if horario_agendado < agora:
                badge += "🔴 Atrasado"
            elif horario_agendado < agora + timedelta(hours=1):
                badge += "🟠 Urgente"
            else:
                badge += "🟢"

            hora_str = obj.scheduled_time.strftime('%H:%M')
            badge += f"<br><small>{hora_str}</small>"

        title_str = f"Agendado para {obj.scheduled_date.strftime('%d/%m')}"
        if obj.scheduled_time:
            title_str += f" às {obj.scheduled_time.strftime('%H:%M')}"

        return format_html('<span title="{}">{}</span>', title_str, badge)


    
    def changelist_view(self, request, extra_context=None):
        extra_context = extra_context or {}
        extra_context["status_legenda"] = {
            "🔴": "Atrasado",
            "🟠": "Urgente (<1h)",
            "🟢": "Sem urgência",
        }
        return super().changelist_view(request, extra_context=extra_context)




    # --------------------------
    # Ações administrativas
    # --------------------------
    @admin.action(description="✅ Marcar como Confirmado")
    def marcar_como_confirmado(self, request, queryset):
        updated = queryset.update(status=OrderStatus.CONFIRMED)
        self.message_user(request, f"{updated} pedidos marcados como Confirmado.")

    @admin.action(description="🚚 Marcar como Entregue")
    def marcar_como_entregue(self, request, queryset):
        now = timezone.now()
        updated = queryset.update(status=OrderStatus.DELIVERED, delivered_at=now)
        self.message_user(request, f"{updated} pedidos marcados como Entregue.")
