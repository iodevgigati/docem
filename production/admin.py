from django.contrib import admin
from django.utils.html import format_html
from django.utils.safestring import mark_safe
from django.urls import reverse
from .models import ProductionOrder, ProductionStep, ProductionBatch, IntermediateProduct, ProductionOrderStatus
from django.utils.timezone import localtime
from django.utils import timezone
from django.templatetags.static import static
from django.utils.encoding import force_str
from django.utils.deprecation import MiddlewareMixin
from bs4 import BeautifulSoup




FALLBACK_IMAGE_URL = "/media/cakes/no-image.png"

# ----------------------------
# Admin: Produto Intermediário
# ----------------------------
@admin.register(IntermediateProduct)
class IntermediateProductAdmin(admin.ModelAdmin):
    list_display = (
        "name", "category", "unit_of_measure", "formatted_stock_badge",
        "is_active", "stock_display", "created_at"
    )
    list_filter = ("is_active", "category", "unit_of_measure")
    search_fields = ("name", "description")
    ordering = ("name",)

    @admin.display(description="Estoque Atual")
    def stock_display(self, obj):
        cor = "#28a745" if obj.stock_quantity > 0 else "#dc3545"
        return format_html('<b style="color:{}">{}</b>', cor, obj.stock_quantity)


# ----------------------------
# Inline: Etapas e Lotes
# ----------------------------
class ProductionStepInline(admin.TabularInline):
    model = ProductionStep
    extra = 0
    readonly_fields = ("step_type", "is_completed", "started_at", "finished_at", "duration_minutes", "status_label")
    can_delete = False
    verbose_name_plural = "Etapas da Produção"

    @admin.display(description="Duração")
    def duration_minutes(self, obj):
        if obj.started_at and obj.finished_at:
            duration = (obj.finished_at - obj.started_at).total_seconds() // 60
            return f"{int(duration)} min"
        elif obj.started_at:
            return "Em andamento"
        return "—"

class ProductionBatchInline(admin.TabularInline):
    model = ProductionBatch
    extra = 0
    readonly_fields = ("batch_code", "produced_quantity", "started_at", "finished_at", "formatted_duration", "ver_estoque")
    can_delete = False
    verbose_name_plural = "Lotes Produzidos"

    def ver_estoque(self, obj):
        if hasattr(obj, "stockitem") and obj.stockitem:
            url = f"/admin/stock/stockitem/{obj.stockitem.id}/change/"
            return format_html('<a class="button" href="{}" target="_blank">🔍 Ver Estoque</a>', url)
        return "—"
    ver_estoque.short_description = "Estoque"



# ----------------------------
# Filtro estratégico agrupado
# ----------------------------
class StatusAgrupadoFilter(admin.SimpleListFilter):
    title = "Status Estratégico"
    parameter_name = "filtro_estrategico"

    def lookups(self, request, model_admin):
        return [
            ("atrasadas", "Atrasadas"),
            ("hoje", "Hoje"),
            ("execucao", "Em Execução"),
            ("concluidas", "Concluídas"),
            ("canceladas", "Canceladas"),
        ]

    def queryset(self, request, queryset):
        hoje = timezone.now().date()
        if self.value() == "atrasadas":
            return queryset.filter(scheduled_date__lt=hoje).exclude(status__in=["concluida", "cancelada"])
        elif self.value() == "hoje":
            return queryset.filter(scheduled_date=hoje)
        elif self.value() == "execucao":
            return queryset.filter(status="em_execucao")
        elif self.value() == "concluidas":
            return queryset.filter(status="concluida")
        elif self.value() == "canceladas":
            return queryset.filter(status="cancelada")
        return queryset


# ----------------------------
# Admin: Ordem de Produção
# ----------------------------
@admin.register(ProductionOrder)
class ProductionOrderAdmin(admin.ModelAdmin):
    class Media:
        js = ("commons/js/tempo_real.js",)
        
    list_display = (
        "cover_image_thumb", "display_product", "production_type",  "quantidade_meta",
        "quantidade_produzida",
        "progress_colored", "scheduled_date", "formatted_status_badge",
        "tempo_total_display", "is_overdue_badge", "batch_count", "pending_steps_badge",
        "etapas_link", "responsible_display", "document_button"
    )


    list_filter = (
        "status", "production_type", "scheduled_date", StatusAgrupadoFilter
    )
    search_fields = ("cake__name", "intermediate_product__name", "notes")
    readonly_fields = (
        "created_at", "updated_at", "formatted_status_badge", "progress_colored", "efficiency_score_display",
        "steps_progress_percentage", "yield_percentage","tempo_total_display",
    )
    ordering = ("-status", "-started_at", "-scheduled_date")
    date_hierarchy = "scheduled_date"
    inlines = [ProductionStepInline, ProductionBatchInline]
    actions = ["iniciar_producao", "concluir_producao", "reabrir_producao"]

    fieldsets = (
        ("Produto e Tipo", {
            "fields": ("production_type", "cake", "intermediate_product")
        }),
        ("Quantidades", {
            "fields": ("quantity", "produced_quantity", "waste_quantity", "rework_quantity")
        }),
        ("Datas e Responsáveis", {
        "fields": ("scheduled_date", "started_at", "finished_at", "tempo_total_display", "responsible")
        }),
        ("Status e Progresso", {
            "fields": ("status", "formatted_status_badge", "progress_colored", "steps_progress_percentage", "yield_percentage", "efficiency_score_display")
        }),
        ("Outros", {
            "classes": ("collapse",),
            "fields": ("notes", "created_at", "updated_at")
        }),
    )

    @admin.display(description="Status")
    def formatted_status_badge(self, obj):
        return obj.formatted_status_badge

    @admin.display(description="Progresso")
    def progress_colored(self, obj):
        pct = obj.progress_percentage
        cor = "#28a745" if pct == 100 else "#ffc107" if pct >= 50 else "#dc3545"
        return format_html('<b style="color:{}">{}%</b>', cor, pct)

    @admin.display(description="Atraso")
    def is_overdue_badge(self, obj):
        if obj.is_overdue:
            return format_html('<span style="color:#dc3545;">❌ Sim</span>')
        elif obj.is_due_today:
            return format_html('<span style="color:#ffc107;">⚠️ Hoje</span>')
        return format_html('<span style="color:#28a745;">✔ Não</span>')

    @admin.display(description="Eficiência")
    def efficiency_score_display(self, obj):
        return f"{obj.efficiency_score}%"

    @admin.action(description="🚀 Marcar como Iniciada")
    def marcar_como_iniciada(self, request, queryset):
        atualizadas = queryset.filter(status="planejada").update(status="em_execucao", started_at=now())
        self.message_user(request, f"{atualizadas} ordem(ns) marcadas como iniciada(s).")

    @admin.action(description="✅ Marcar como Concluída")
    def marcar_como_concluida(self, request, queryset):
        atualizadas = queryset.filter(status="em_execucao").update(status="concluida", finished_at=now())
        self.message_user(request, f"{atualizadas} ordem(ns) marcadas como concluída(s).")

    @admin.display(description="Etapas Pendentes")
    def pending_steps_badge(self, obj):
        count = obj.steps.filter(is_completed=False).count()
        if count == 0:
            return format_html('<span class="badge bg-success">✔ 0</span>')
        elif count <= 2:
            return format_html('<span class="badge bg-warning text-dark">⚠ {} pendente(s)</span>', count)
        return format_html('<span class="badge bg-warning text-dark" title="Etapas ainda não concluídas">⚠ {} pendente(s)</span>', count)
    
    @admin.display(description="Lotes Produzidos")
    def batch_count(self, obj):
        count = obj.batches.count()
        cor = "#dc3545" if count == 0 else "#28a745"
        dica = "Esta ordem ainda não gerou nenhum lote." if count == 0 else "Total de lotes gerados para esta ordem."
        return format_html('<span title="{}" style="color:{};"><b>{}</b></span>', dica, cor, count)
    
    @admin.display(description="Imagem")
    def cover_image_thumb(self, obj):
        from django.utils.timezone import localtime

        if obj.production_type == "final" and obj.cake:
            cover = obj.cake.images.filter(is_cover=True).first()
            if cover and cover.image:
                # Calcular duração
                if obj.finished_at and obj.started_at:
                    total_seconds = obj.production_duration_seconds
                    horas = total_seconds // 3600
                    minutos = (total_seconds % 3600) // 60
                    duracao = f"{horas}h {minutos}min"
                elif obj.started_at:
                    duracao = "Em execução"
                else:
                    duracao = "—"

                # Eficiência textual com badge emoji
                eff = getattr(obj, "efficiency_score", 0) or 0
                if eff >= 90:
                    emoji_eff = "✅ Excelente"
                elif eff >= 60:
                    emoji_eff = "⚠️ Regular"
                else:
                    emoji_eff = "❌ Baixa"

                tooltip = "\n".join([
                    f"📦 Produto: {obj.display_product}",
                    f"🕒 Duração: {duracao}",
                    f"⏱ Início: {localtime(obj.started_at).strftime('%d/%m %H:%M') if obj.started_at else '—'}",
                    f"🏁 Término: {localtime(obj.finished_at).strftime('%d/%m %H:%M') if obj.finished_at else '—'}",
                    f"📈 Eficiência: {eff:.0f}% — {emoji_eff}",
                ])

                return format_html(
                    '<img src="{}" width="80" height="60" style="object-fit: cover; border-radius: 6px; border: 1px solid #ccc;" title="{}" />',
                    cover.image.url,
                    tooltip
                )

        return format_html(
            '<div title="Sem imagem de capa" style="width: 80px; height: 60px; background: #f8f9fa; border-radius: 6px; border: 1px solid #ccc; display: flex; align-items: center; justify-content: center; font-size: 12px; color: #aaa;">—</div>'
        )


    
    cover_image_thumb.short_description = "Imagem"

    def cover_image_preview(self, obj):
        if obj.production_type == "final" and obj.cake:
            cover = obj.cake.images.filter(is_cover=True).first()
            if cover and cover.image:
                return format_html(
                    '<a href="{0}" target="_blank">'
                    '<img src="{0}" width="300" style="border-radius: 8px; border: 1px solid #ccc;" /></a>',
                    cover.image.url
                )
        return format_html('<img src="{}" width="300" style="opacity: 0.5;" />', FALLBACK_IMAGE_URL)
    cover_image_preview.short_description = "Imagem principal"


    @admin.display(description="Responsável")
    def responsible_display(self, obj):
        if obj.responsible:
            return obj.responsible.get_full_name() or obj.responsible.username
        return format_html(
            '<span class="badge bg-secondary text-light" title="Nenhum responsável atribuído">Não definido</span>'
        )
    
    @admin.display(description="Etapas")
    def etapas_link(self, obj):
        return format_html(
            '<a class="btn btn-sm btn-outline-info" href="/admin/production/productionstep/?order__id__exact={}">Ver etapas</a>',
            obj.pk
        )

    @admin.action(description="🚀 Iniciar Produção")
    def iniciar_producao(self, request, queryset):
        atualizadas = 0
        for order in queryset.filter(status=ProductionOrderStatus.PLANNED):
            if not order.started_at:
                order.started_at = timezone.now()
            order.status = ProductionOrderStatus.IN_PROGRESS
            order.save()
            atualizadas += 1
        self.message_user(request, f"{atualizadas} ordem(ns) marcadas como em execução.")
    
    @admin.action(description="✅ Concluir Produção")
    def concluir_producao(self, request, queryset):
        atualizadas = 0
        for order in queryset.filter(status=ProductionOrderStatus.IN_PROGRESS):
            if not order.finished_at:
                order.finished_at = timezone.now()
            order.status = ProductionOrderStatus.COMPLETED
            order.save()
            atualizadas += 1
        self.message_user(request, f"{atualizadas} ordem(ns) marcadas como concluída(s).")

    
    @admin.display(description="⏱ Tempo Total")
    def tempo_total_display(self, obj):
        from django.utils.timezone import localtime

        if obj.finished_at and obj.started_at:
            total_seconds = obj.production_duration_seconds
            horas = total_seconds // 3600
            minutos = (total_seconds % 3600) // 60
            segundos = total_seconds % 60

            if horas >= 3:
                cor = "#dc3545"     # vermelho
            elif horas >= 1:
                cor = "#ffc107"     # amarelo
            else:
                cor = "#28a745"     # verde

            return format_html(
                '<b style="color:{};">{}{}</b>',
                cor,
                f"{horas}h " if horas else "",
                f"{minutos}min {segundos}s"
            )

        elif obj.started_at:
            # Ainda em execução, ativa o cronômetro JS
            inicio_iso = localtime(obj.started_at).isoformat()
            return format_html('<span class="cronometro" data-inicio="{}">⏳</span>', inicio_iso)

        return "-"

    def changelist_view(self, request, extra_context=None):
        js_inline = """..."""
        extra_context = extra_context or {}
        extra_context["media"] = mark_safe(js_inline)
        return super().changelist_view(request, extra_context=extra_context)


    
    @admin.action(description="🔁 Reabrir Produção")
    def reabrir_producao(self, request, queryset):
        atualizadas = 0
        for order in queryset.filter(status=ProductionOrderStatus.COMPLETED):
            order.status = ProductionOrderStatus.IN_PROGRESS
            order.finished_at = None
            order.save()
            atualizadas += 1
        self.message_user(request, f"{atualizadas} ordem(ns) reabertas com sucesso.")
    
    @admin.display(ordering="started_at", description="Início")
    def started_at_display(self, obj):
        return localtime(obj.started_at).strftime("%H:%M %d/%m") if obj.started_at else "-"

    @admin.action(description="⏸️ Pausar Produção (em breve)", permissions=["disabled"])
    def pausar_producao(self, request, queryset):
        self.message_user(request, "Funcionalidade ainda não implementada.")
    
    @admin.display(description="🔎 Insights")
    def quick_insights(self, obj):
        insights = []
        if obj.is_overdue:
            insights.append("⚠️ Atrasada")
        if obj.efficiency_score and obj.efficiency_score < 60:
            insights.append("📉 Ineficiente")
        if obj.batches.count() == 0:
            insights.append("📦 Sem lotes")
        return format_html("<br>".join(insights)) if insights else "✔ OK"
    
    @admin.display(description="Insight: Eficiência")
    def eficiencia_insight_box(self, obj):
        val = getattr(obj, "efficiency_score", 0) or 0

        if val >= 90:
            cor = "#28a745"  # verde
            emoji = "✅ Excelente"
            bg = "#d4edda"
        elif val >= 60:
            cor = "#ffc107"  # amarelo
            emoji = "⚠️ Regular"
            bg = "#fff3cd"
        else:
            cor = "#dc3545"  # vermelho
            emoji = "❌ Baixa"
            bg = "#f8d7da"

        return format_html(
            '<div style="background-color:{}; padding:10px; border-radius:8px; border:1px solid {}; margin-bottom:10px;">'
            '<b style="color:{};">{}</b><br>'
            '<span style="font-size:24px;">{}%</span>'
            '</div>',
            bg, cor, cor, emoji, int(val)
    )

    @admin.display(description="Eficiência")
    def efficiency_badge(self, obj):
        val = getattr(obj, "efficiency_score", 0) or 0
        if val >= 90:
            cor = "#28a745"  # verde
            emoji = "✅"
        elif val >= 60:
            cor = "#ffc107"  # amarelo
            emoji = "⚠️"
        else:
            cor = "#dc3545"  # vermelho
            emoji = "❌"
        return format_html(
            '<span class="badge" style="background-color:{}; color:white; padding:5px 8px; border-radius:6px;">{} {}%</span>',
            cor, emoji, int(val)
        )


    @admin.display(description="Meta")
    def quantidade_meta(self, obj):
        return obj.quantity

    @admin.display(description="Produzido")
    def quantidade_produzida(self, obj):
        return obj.produced_quantity
    
    @admin.display(description="📄 Documento")
    def document_button(self, obj):
        url = reverse("production_order_print", args=[obj.pk])
        return format_html('<a class="button" href="{}" target="_blank">Ver Documento</a>', url)


@admin.register(ProductionStep)
class ProductionStepAdmin(admin.ModelAdmin):
    list_display = (
        "order_link", "step_type_badge", "status_badge",
        "started_at_display", "finished_at_display",
        "duration_badge", "responsible_display", "is_completed_badge"
    )
    list_filter = ("step_type", "is_completed")
    search_fields = ("order__cake__name", "order__intermediate_product__name", "description")
    ordering = ("-started_at",)
    list_per_page = 25

    readonly_fields = ("duration_display", "status_label_display")
    
    fieldsets = (
        ("🧱 Etapa de Produção", {
            "fields": ("order", "step_type", "description")
        }),
        ("⏱ Execução", {
            "fields": (
                "started_at", "finished_at", "duration_display",
                "responsible", "is_completed"
            )
        })
    )

    # ---------- Visualizações ----------

    @admin.display(description="Ordem de Produção")
    def order_link(self, obj):
        url = reverse("admin:production_productionorder_change", args=[str(obj.order.pk)])
        return format_html(
            '<a href="{}">#{} — {}</a>',
            url,
            str(obj.order.pk)[:8],
            obj.order.display_product
        )

    @admin.display(description="Etapa")
    def step_type_badge(self, obj):
        return format_html(
            '<span class="badge bg-primary">{}</span>',
            obj.get_step_type_display()
        )

    @admin.display(description="Status")
    def status_badge(self, obj):
        if obj.is_completed:
            cor, texto, emoji = "#28a745", "Concluída", "✅"
        elif obj.started_at:
            cor, texto, emoji = "#17a2b8", "Em execução", "⏳"
        else:
            cor, texto, emoji = "#ffc107", "Pendente", "❗"
        return format_html(
            '<span class="badge" style="background:{};color:white;">{} {}</span>',
            cor, emoji, texto
        )

    @admin.display(description="Status Atual")
    def status_display(self, obj):
        return obj.status_label

    @admin.display(description="Início")
    def started_at_display(self, obj):
        return localtime(obj.started_at).strftime("%d/%m %H:%M") if obj.started_at else "—"

    @admin.display(description="Fim")
    def finished_at_display(self, obj):
        return localtime(obj.finished_at).strftime("%d/%m %H:%M") if obj.finished_at else "—"

    @admin.display(description="⏱ Duração")
    def duration_badge(self, obj):
        if obj.started_at and obj.finished_at:
            total_seconds = int((obj.finished_at - obj.started_at).total_seconds())
            minutos = total_seconds // 60
            cor = "#28a745" if minutos <= 30 else "#ffc107" if minutos <= 120 else "#dc3545"
            return format_html('<span class="badge" style="background:{};">{} min</span>', cor, minutos)
        elif obj.started_at:
            return format_html('<span style="color:#17a2b8;">⏳ Em andamento</span>')
        return "—"

    @admin.display(description="Concluído?")
    def is_completed_badge(self, obj):
        return format_html(
            '<span style="color:{};">{}</span>',
            "#28a745" if obj.is_completed else "#dc3545",
            "✔ Sim" if obj.is_completed else "✘ Não"
        )

    @admin.display(description="Responsável")
    def responsible_display(self, obj):
        return obj.responsible.get_full_name() if obj.responsible else format_html(
            '<span style="color:#888;">Não definido</span>'
        )

    @admin.display(description="⏱ Tempo Total")
    def duration_display(self, obj):
        if obj.started_at and obj.finished_at:
            total_seconds = int((obj.finished_at - obj.started_at).total_seconds())
            horas = total_seconds // 3600
            minutos = (total_seconds % 3600) // 60
            segundos = total_seconds % 60
            return f"{horas}h {minutos}min {segundos}s"
        return "-"

    # ---------- Lógica extra ----------

    def save_model(self, request, obj, form, change):
        if not obj.responsible:
            obj.responsible = request.user
        super().save_model(request, obj, form, change)
    
    @admin.display(description="Status Atual")
    def status_label_display(self, obj):
        return obj.status_label

# ----------------------------
# Admin: Lote de Produção
# ----------------------------
@admin.register(ProductionBatch)
class ProductionBatchAdmin(admin.ModelAdmin):
    list_display = (
        "batch_code", "order", "produced_quantity",
        "started_at_local", "finished_at_local", "formatted_duration"
    )
    search_fields = ("batch_code", "order__cake__name", "order__intermediate_product__name")
    list_filter = ("started_at",)
    ordering = ("-started_at",)

    @admin.display(description="Início")
    def started_at_local(self, obj):
        return localtime(obj.started_at).strftime('%d/%m/%Y %H:%M') if obj.started_at else "-"

    @admin.display(description="Fim")
    def finished_at_local(self, obj):
        return localtime(obj.finished_at).strftime('%d/%m/%Y %H:%M') if obj.finished_at else "-"