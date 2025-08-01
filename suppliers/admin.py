from django.contrib import admin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from suppliers.models import Supplier, SupplierType, ContactChannel, SupplierLocation


# ---------------------------------------------
# INLINE: Localizações do Fornecedor (Filiais)
# ---------------------------------------------
class SupplierLocationInline(admin.TabularInline):
    model = SupplierLocation
    extra = 1
    fields = ("name", "city", "state", "phone", "email")
    verbose_name = "Unidade/Filial"
    verbose_name_plural = "Localizações do Fornecedor"
    show_change_link = True


# ---------------------------------------------
# FILTERS PERSONALIZADOS
# ---------------------------------------------
class SupplierTypeFilter(admin.SimpleListFilter):
    title = "Tipo de Fornecedor"
    parameter_name = "supplier_type"

    def lookups(self, request, model_admin):
        return SupplierType.choices

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(supplier_type=self.value())
        return queryset


class ContactChannelFilter(admin.SimpleListFilter):
    title = "Canal de Contato"
    parameter_name = "contact_channel"

    def lookups(self, request, model_admin):
        return ContactChannel.choices

    def queryset(self, request, queryset):
        value = self.value()
        if value == ContactChannel.WHATSAPP:
            return queryset.exclude(phone="").filter(phone__icontains="55")
        elif value == ContactChannel.EMAIL:
            return queryset.exclude(email="")
        elif value == ContactChannel.WEBSITE:
            return queryset.exclude(website="")
        return queryset


class IsActiveFilter(admin.SimpleListFilter):
    title = "Status"
    parameter_name = "ativo"

    def lookups(self, request, model_admin):
        return [
            ("ativos", "Somente Ativos"),
            ("inativos", "Inativos")
        ]

    def queryset(self, request, queryset):
        if self.value() == "ativos":
            return queryset.filter(is_active=True)
        elif self.value() == "inativos":
            return queryset.filter(is_active=False)
        return queryset


# ---------------------------------------------
# ADMIN PRINCIPAL: Fornecedor
# ---------------------------------------------
@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    list_display = (
        "name", "type_badge", "contact_person", "main_contact",   "locations_summary", "status_badge", "created_at"
    )
    list_display_links = ("name",)
    list_filter = (
        SupplierTypeFilter, ContactChannelFilter, IsActiveFilter
    )
    search_fields = ("name", "cnpj", "contact_person", "email", "phone", "notes")
    readonly_fields = ("created_at", "updated_at")
    ordering = ("name",)
    list_per_page = 25
    inlines = [SupplierLocationInline]

    fieldsets = (
        ("🏷️ Identificação", {
            "fields": ("name", "cnpj", "state_registration", "supplier_type", "is_active")
        }),
        ("📞 Contatos", {
            "fields": ("contact_person", "phone", "email", "website")
        }),
        ("🧠 Notas Internas", {
            "fields": ("notes",)
        }),
        ("🕓 Auditoria", {
            "fields": ("created_at", "updated_at")
        }),
    )

    # --------------------------
    # Badges visuais estratégicas
    # --------------------------
    @admin.display(description="Tipo", ordering="supplier_type")
    def type_badge(self, obj):
        cor = {
            SupplierType.MANUFACTURER: "#007bff",
            SupplierType.WHOLESALER: "#28a745",
            SupplierType.RETAILER: "#ffc107",
            SupplierType.SERVICE: "#17a2b8",
            SupplierType.IMPORTER: "#6610f2",
            SupplierType.OTHER: "#6c757d",
        }.get(obj.supplier_type, "#6c757d")
        return format_html(
            '<span style="background-color:{};color:white;padding:2px 8px;border-radius:8px;">{}</span>',
            cor, obj.get_supplier_type_display()
        )

    @admin.display(description="Status")
    def status_badge(self, obj):
        color = "#28a745" if obj.is_active else "#dc3545"
        label = "Ativo" if obj.is_active else "Inativo"
        return format_html('<b style="color:{};">{}</b>', color, label)

    @admin.display(description="Contato")
    def main_contact(self, obj):
        icons = ""
        if obj.phone:
            icons += f'<a href="https://wa.me/{obj.phone}" target="_blank" title="WhatsApp"><span>📱</span></a> '
        if obj.email:
            icons += f'<a href="mailto:{obj.email}" title="E-mail"><span>✉️</span></a> '
        if obj.website:
            icons += f'<a href="{obj.website}" target="_blank" title="Site"><span>🌐</span></a>'
        return format_html(icons or "-")

    # --------------------------
    # Ações administrativas
    # --------------------------
    actions = ["ativar_fornecedores", "desativar_fornecedores"]

    @admin.action(description="✅ Ativar fornecedores selecionados")
    def ativar_fornecedores(self, request, queryset):
        updated = queryset.update(is_active=True)
        self.message_user(request, f"{updated} fornecedor(es) ativado(s).")

    @admin.action(description="🚫 Desativar fornecedores selecionados")
    def desativar_fornecedores(self, request, queryset):
        updated = queryset.update(is_active=False)
        self.message_user(request, f"{updated} fornecedor(es) desativado(s).")
        
