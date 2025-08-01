#suppliers\models.py

import uuid
from django.db import models
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html, format_html_join
from django.utils.safestring import mark_safe



# --------------------------------------------------
# Enum: Tipo de Fornecedor
# --------------------------------------------------
class SupplierType(models.TextChoices):
    MANUFACTURER = "manufacturer", _("Fabricante")
    WHOLESALER = "wholesaler", _("Atacadista")
    RETAILER = "retailer", _("Varejista")
    SERVICE = "service", _("Prestador de Serviço")
    IMPORTER = "importer", _("Importador")
    OTHER = "other", _("Outro")


# --------------------------------------------------
# Enum: Canal de Contato
# --------------------------------------------------
class ContactChannel(models.TextChoices):
    EMAIL = "email", _("E-mail")
    PHONE = "phone", _("Telefone")
    WHATSAPP = "whatsapp", _("WhatsApp")
    WEBSITE = "website", _("Website")
    SOCIAL_MEDIA = "social_media", _("Rede Social")
    OTHER = "other", _("Outro")


# --------------------------------------------------
# Modelo: Fornecedor
# --------------------------------------------------
class Supplier(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Identificação
    name = models.CharField(_("Nome/Razão Social"), max_length=255)
    cnpj = models.CharField(_("CNPJ"), max_length=18, blank=True)
    state_registration = models.CharField(_("Inscrição Estadual"), max_length=32, blank=True)

    # Classificação
    supplier_type = models.CharField(
        _("Tipo de Fornecedor"),
        max_length=20,
        choices=SupplierType.choices,
        default=SupplierType.OTHER
    )
    is_active = models.BooleanField(_("Ativo?"), default=True)

    # Contato principal
    phone = models.CharField(_("Telefone"), max_length=32, blank=True)
    email = models.EmailField(_("E-mail"), blank=True)
    website = models.URLField(_("Website"), blank=True)
    contact_person = models.CharField(_("Pessoa de Contato"), max_length=64, blank=True)

    # Observações
    notes = models.TextField(_("Observações Internas"), blank=True)

    # Auditoria
    created_at = models.DateTimeField(_("Criado em"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Atualizado em"), auto_now=True)

    class Meta:
        verbose_name = _("Fornecedor")
        verbose_name_plural = _("Fornecedores")
        ordering = ["name"]

    def __str__(self):
        return self.name

    # --------------------------------------
    # Propriedades Auxiliares Estratégicas
    # --------------------------------------

    @property
    def formatted_cnpj(self):
        cnpj = self.cnpj.replace(".", "").replace("/", "").replace("-", "")
        if len(cnpj) == 14:
            return f"{cnpj[:2]}.{cnpj[2:5]}.{cnpj[5:8]}/{cnpj[8:12]}-{cnpj[12:]}"
        return self.cnpj or "-"

    @property
    def contact_summary(self):
        parts = []
        if self.phone:
            parts.append(f"📞 {self.phone}")
        if self.email:
            parts.append(f"✉️ {self.email}")
        if self.website:
            parts.append(f"🌐 {self.website}")
        return " | ".join(parts) or "-"

    @property
    def status_badge(self):
        if self.is_active:
            return format_html('<span class="badge bg-success">Ativo</span>')
        return format_html('<span class="badge bg-secondary">Inativo</span>')

    @property
    def supplier_type_badge(self):
        colors = {
            "manufacturer": "#0d6efd",
            "wholesaler": "#6f42c1",
            "retailer": "#fd7e14",
            "service": "#198754",
            "importer": "#6610f2",
            "other": "#6c757d",
        }
        color = colors.get(self.supplier_type, "#adb5bd")
        return format_html(
            '<span class="badge" style="background-color:{}">{}</span>',
            color, self.get_supplier_type_display()
        )
    
    @property
    def locations_summary(self):
        qs = self.locations.all()
        if not qs.exists():
            return format_html('<span style="opacity:0.6;">Nenhuma localização</span>')
        return format_html_join(
            mark_safe("<br>"),
            '<span class="badge bg-light text-dark">{}, {}</span>',
            ((l.city, l.state) for l in qs)
        )



# --------------------------------------------------
# Modelo: Localização Física do Fornecedor
# --------------------------------------------------
class SupplierLocation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    supplier = models.ForeignKey(Supplier, on_delete=models.CASCADE, related_name="locations")
    name = models.CharField(_("Nome da Unidade"), max_length=100)
    address = models.CharField(_("Endereço"), max_length=255, blank=True)
    city = models.CharField(_("Cidade"), max_length=64)
    state = models.CharField(_("Estado"), max_length=2)
    zip_code = models.CharField(_("CEP"), max_length=10, blank=True)
    country = models.CharField(_("País"), max_length=64, default="Brasil")

    phone = models.CharField(_("Telefone"), max_length=32, blank=True)
    email = models.EmailField(_("E-mail"), blank=True)

    created_at = models.DateTimeField(_("Criado em"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Atualizado em"), auto_now=True)

    class Meta:
        verbose_name = _("Localização do Fornecedor")
        verbose_name_plural = _("Localizações de Fornecedor")
        ordering = ["supplier__name", "city"]

    def __str__(self):
        return f"{self.name} - {self.city}/{self.state}"

    @property
    def full_location(self):
        return f"{self.city}/{self.state}"

    @property
    def contact_info(self):
        parts = []
        if self.phone:
            parts.append(f"📞 {self.phone}")
        if self.email:
            parts.append(f"✉️ {self.email}")
        return " | ".join(parts) or "-"
    

