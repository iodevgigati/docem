#atalog\admin.py
from django.contrib import admin
from django.contrib.admin import SimpleListFilter
from django.utils.html import format_html
from django.urls import reverse, NoReverseMatch
from django.utils.translation import gettext_lazy as _

from .models import CatalogProduct, CatalogProductItem, CatalogCategory
from catalog.models.product import CatalogPriority
from adminsortable2.admin import SortableAdminMixin


# ----------------------------------------
# INLINE: Itens do Combo
# ----------------------------------------
class CatalogProductItemInline(admin.TabularInline):
    model = CatalogProductItem
    fk_name = "catalog_product"
    extra = 1
    fields = ("item", "quantity", "display_badge", "notes", "display_notes")
    readonly_fields = ("display_badge", "display_notes")
    autocomplete_fields = ("item",)
    verbose_name = "Item do Combo"
    verbose_name_plural = "Itens deste Combo"

    def has_add_permission(self, request, obj):
        return obj and obj.is_combo


# ----------------------------------------
# FILTER: Prioridade
# ----------------------------------------
class PriorityFilter(admin.SimpleListFilter):
    title = "Prioridade"
    parameter_name = "order_priority"

    def lookups(self, request, model_admin):
        return [
            (CatalogPriority.HIGH, "Alta"),
            (CatalogPriority.MEDIUM, "Média"),
            (CatalogPriority.LOW, "Baixa"),
        ]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(order_priority=self.value())
        return queryset


# ----------------------------------------
# FILTER: Combo
# ----------------------------------------
class ComboCompositionFilter(SimpleListFilter):
    title = "Composição"
    parameter_name = "composition_status"

    def lookups(self, request, model_admin):
        return [
            ("complete", "Composição Completa"),
            ("incomplete", "Incompleta"),
        ]

    def queryset(self, request, queryset):
        if self.value() == "complete":
            return queryset.filter(type="combo", items__isnull=False).distinct()
        elif self.value() == "incomplete":
            return queryset.filter(type="combo").exclude(items__isnull=False)
        return queryset


# ----------------------------------------
# ADMIN: Produto de Catálogo
# ----------------------------------------
@admin.register(CatalogProduct)
class CatalogProductAdmin(SortableAdminMixin, admin.ModelAdmin):
    class Media:
        css = {
            "all": ("css/admin_custom.css",)
        }
    list_display = (
        "cover_image_thumb", "name", "type_badge", "composition_badge",
        "product_reference_link", "featured_badge", "priority_badge", "status_badge",
        "created_at"
    )
    list_filter = ("is_active", PriorityFilter, ComboCompositionFilter, "created_at")
    search_fields = ("name", "slug", "description")
    autocomplete_fields = ("cake",)
    inlines = [CatalogProductItemInline]
    readonly_fields = ("created_at", "updated_at")
    list_display_links = ("name",)
    ordering = ("sort_order", "order_priority", "name")
    list_per_page = 25
    actions = ["marcar_como_destaque", "remover_destaque", "desativar_combos_incompletos"]

    fieldsets = (
        ("🧁 Informações Básicas", {
            "fields": ("name", "slug", "type", "description", "cover_image")
        }),
        ("🔗 Integração com Produto", {
            "fields": ("cake",)
        }),
        ("📌 Configurações de Catálogo", {
            "fields": ("is_active", "is_featured", "order_priority")
        }),
        ("🕒 Auditoria", {
            "fields": ("created_at", "updated_at")
        }),
    )

    def get_fieldsets(self, request, obj=None):
        fieldsets = list(super().get_fieldsets(request, obj))
        if obj:
            for name, opts in fieldsets:
                if name == "📌 Configurações de Catálogo":
                    opts["fields"] = list(opts["fields"]) + ["catalog_url"]
        return fieldsets

    def get_readonly_fields(self, request, obj=None):
        if obj:
            return ("created_at", "updated_at", "catalog_url")
        return ("created_at", "updated_at")

    @admin.display(description="Prioridade", ordering="order_priority")
    def priority_badge(self, obj):
        color = {
            CatalogPriority.HIGH: "#dc3545",
            CatalogPriority.MEDIUM: "#ffc107",
            CatalogPriority.LOW: "#28a745",
        }.get(obj.order_priority, "#6c757d")
        label = CatalogPriority(obj.order_priority).label
        return format_html(
            '<span class="badge" style="background-color:{}; color:white; padding:4px 8px;">{}</span>',
            color, label
        )

    @admin.display(description="Link Público")
    def catalog_url(self, obj):
        if obj and obj.slug:
            try:
                url = reverse("catalog:product_detail", kwargs={"slug": obj.slug})
                return format_html('<a href="{}" target="_blank">🔗 Ver no site</a>', url)
            except NoReverseMatch:
                return "-"
        return "-"

    @admin.display(description="Composição")
    def composition_badge(self, obj):
        if obj.is_combo:
            has_items = obj.items.exists()
            cor = "#28a745" if has_items else "#ffc107"
            texto = "Completo" if has_items else "Incompleto"
            return format_html('<span class="badge" style="background-color:{}">{}</span>', cor, texto)
        return "-"

    @admin.display(description="Produto Original")
    def product_reference_link(self, obj):
        ref = obj.product_reference
        if ref:
            try:
                url = reverse("admin:cakes_cake_change", args=[ref.id])
                return format_html('<a href="{}">🎂 {}</a>', url, ref.name)
            except:
                return str(ref)
        return "-"

    @admin.display(description="Destaque")
    def featured_badge(self, obj):
        if obj.is_featured:
            return format_html('<span class="badge bg-warning text-dark">🌟 Destaque</span>')
        return "-"

    @admin.action(description="📌 Marcar como destaque no catálogo")
    def marcar_como_destaque(self, request, queryset):
        updated = queryset.update(is_featured=True)
        self.message_user(request, f"{updated} produto(s) marcado(s) como destaque.")

    @admin.action(description="❌ Remover destaque")
    def remover_destaque(self, request, queryset):
        updated = queryset.update(is_featured=False)
        self.message_user(request, f"{updated} produto(s) atualizado(s).")

    @admin.action(description="❌ Desativar combos incompletos")
    def desativar_combos_incompletos(self, request, queryset):
        atualizados = queryset.filter(type="combo").exclude(items__isnull=False).update(is_active=False)
        self.message_user(request, f"{atualizados} combos desativados por estarem incompletos.")

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related("cake")

    def changelist_view(self, request, extra_context=None):
        self.list_display_links = ("name",)
        return super().changelist_view(request, extra_context)

    def get_row_css(self, obj, index):
        return "table-secondary" if not obj.is_active else ""



# ----------------------------------------
# ADMIN: Categoria de Catálogo
# ----------------------------------------
@admin.register(CatalogCategory)
class CatalogCategoryAdmin(admin.ModelAdmin):
    list_display = (
        "display_icon", "name", "active_badge",
        "is_featured", "priority_badge", "total_products", "created_at"
    )
    list_filter = ("is_active", "is_featured")
    search_fields = ("name", "slug", "description")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("order_priority", "name")
    list_display_links = ("name",)
    list_per_page = 25

    fieldsets = (
        ("📂 Dados da Categoria", {
            "fields": ("name", "slug", "description", "icon")
        }),
        ("📌 Exibição", {
            "fields": ("is_active", "is_featured", "order_priority")
        }),
        ("🕒 Auditoria", {
            "fields": ("created_at", "updated_at")
        }),
    )

    @admin.display(description="Prioridade", ordering="order_priority")
    def priority_badge(self, obj):
        color_map = {
            CatalogPriority.HIGH: "#dc3545",
            CatalogPriority.MEDIUM: "#ffc107",
            CatalogPriority.LOW: "#28a745",
        }
        icon_map = {
            CatalogPriority.HIGH: "⬆️",
            CatalogPriority.MEDIUM: "➡️",
            CatalogPriority.LOW: "⬇️",
        }

        priority = CatalogPriority(obj.order_priority) if obj.order_priority in CatalogPriority.values else None
        label = priority.label if priority else "Desconhecida"
        color = color_map.get(priority, "#6c757d")
        icon = icon_map.get(priority, "❓")

        return format_html(
            '<span class="badge" style="background-color:{}; color:white; padding:4px 8px;">{} {}</span>',
            color, icon, label
        )


# ----------------------------------------
# ADMIN: Itens de Combo (acesso direto)
# ----------------------------------------
@admin.register(CatalogProductItem)
class CatalogProductItemAdmin(admin.ModelAdmin):
    list_display = ("catalog_product", "item", "quantity", "display_badge", "notes")
    search_fields = ("catalog_product__name", "item__name", "notes")
    autocomplete_fields = ("catalog_product", "item")
    list_filter = ("catalog_product__type", "item__type")
    ordering = ("catalog_product__name", "item__name")
