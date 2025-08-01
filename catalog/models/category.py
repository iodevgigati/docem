#catalog\models\category.py
import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html


class CatalogCategory(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    name = models.CharField(_("Nome"), max_length=100, unique=True)
    slug = models.SlugField(_("Slug"), max_length=120, unique=True)

    description = models.TextField(_("Descrição"), blank=True)
    icon = models.CharField(
        _("Ícone (classe CSS)"),
        max_length=50,
        blank=True,
        help_text=_("Classe do ícone para exibição, ex: 'fas fa-birthday-cake'")
    )

    is_active = models.BooleanField(_("Ativa?"), default=True)
    is_featured = models.BooleanField(
        _("Destacada?"),
        default=False,
        help_text=_("Se marcada, será exibida com prioridade na vitrine")
    )

    order_priority = models.PositiveIntegerField(
        _("Prioridade de Ordenação"),
        default=0,
        help_text=_("Categorias com menor número aparecem primeiro")
    )

    created_at = models.DateTimeField(_("Criado em"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Atualizado em"), auto_now=True)

    class Meta:
        verbose_name = _("Categoria do Catálogo")
        verbose_name_plural = _("Categorias do Catálogo")
        ordering = ["order_priority", "name"]

    def __str__(self):
        return self.name

    @property
    def display_icon(self):
        return format_html('<i class="{}"></i>', self.icon) if self.icon else ""

    @property
    def active_badge(self):
        color = "#28a745" if self.is_active else "#dc3545"
        status = "Ativa" if self.is_active else "Inativa"
        return format_html('<span class="badge" style="background-color:{}">{}</span>', color, status)

    @property
    def total_products(self):
        return self.products.count()
    
    @property
    def slug_or_name(self):
        return self.slug or self.name.lower().replace(" ", "-")

