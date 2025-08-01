#catalog\models\product_item.py
import uuid
from django.db import models
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html


class CatalogProductItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    catalog_product = models.ForeignKey(
        "catalog.CatalogProduct",
        on_delete=models.CASCADE,
        related_name="items",
        limit_choices_to={"type": "combo"},
        verbose_name=_("Combo")
    )

    item = models.ForeignKey(
        "catalog.CatalogProduct",
        on_delete=models.PROTECT,
        related_name="included_in_combos",
        verbose_name=_("Produto incluso")
    )

    quantity = models.PositiveIntegerField(
        _("Quantidade"),
        default=1,
        help_text=_("Quantidade do produto incluso neste combo")
    )

    notes = models.CharField(
        _("Notas adicionais"),
        max_length=255,
        blank=True,
        help_text=_("Observações específicas sobre este item no combo (ex: sabor, variação)")
    )

    created_at = models.DateTimeField(_("Criado em"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Atualizado em"), auto_now=True)

    class Meta:
        verbose_name = _("Item do Combo")
        verbose_name_plural = _("Itens do Combo")
        ordering = ["catalog_product__name", "item__name"]
        unique_together = ("catalog_product", "item")

    def __str__(self):
        return f"{self.quantity}x {self.item.name}"

    @property
    def item_type_display(self):
        return self.item.get_type_display()

    @property
    def has_notes(self):
        return bool(self.notes)

    @property
    def display_badge(self):
        return format_html(
            '<span class="badge bg-primary">{}</span>',
            self.item_type_display
        )

    @property
    def total_estimated_price(self):
        if self.item.estimated_price:
            return round(self.item.estimated_price * self.quantity, 2)
        return 0.00
    
    @property
    def display_notes(self):
        return f" ({self.notes})" if self.notes else ""

