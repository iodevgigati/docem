#order\models\order_item.py
import uuid
from decimal import Decimal
from django.db import models
from django.utils.translation import gettext_lazy as _

class OrderItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    order = models.ForeignKey(
       "order.Order",
        on_delete=models.CASCADE,
        related_name="items",
        verbose_name=_("Pedido")
    )

    product = models.ForeignKey(
        "catalog.CatalogProduct", 
        on_delete=models.PROTECT,
        related_name="order_items",
        verbose_name=_("Produto")
    )

    product_name_snapshot = models.CharField(
        _("Nome do Produto"),
        max_length=255,
        help_text=_("Nome no momento da venda (congelado)")
    )

    quantity = models.PositiveIntegerField(_("Quantidade"), default=1)

    unit_price = models.DecimalField(
        _("Preço Unitário"),
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text=_("Valor unitário no momento da venda")
    )

    total_price = models.DecimalField(
        _("Valor Total"),
        max_digits=10,
        decimal_places=2,
        default=Decimal("0.00"),
        help_text=_("Preço unitário x quantidade")
    )

    notes = models.TextField(
        _("Observações"),
        blank=True,
        help_text=_("Ex: 'sem açúcar', 'substituir cobertura', etc.")
    )

    created_at = models.DateTimeField(_("Criado em"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Atualizado em"), auto_now=True)

    class Meta:
        verbose_name = _("Item do Pedido")
        verbose_name_plural = _("Itens do Pedido")
        ordering = ["order__created_at"]

    def __str__(self):
        return f"{self.quantity}x {self.product_name_snapshot} - R$ {self.total_price:.2f}"
    

    def save(self, *args, **kwargs):
        if self.product:
            if not self.product_name_snapshot:
                self.product_name_snapshot = self.product.name

            # Evita erro se estimated_price for None
            if not self.unit_price or self.unit_price == Decimal("0.00"):
                self.unit_price = self.product.estimated_price or Decimal("0.00")

        # Mesmo se produto estiver vazio, calcula com o que tiver
        self.total_price = self.unit_price * self.quantity
        super().save(*args, **kwargs)



    # --------------------------
    # Propriedades auxiliares
    # --------------------------

    @property
    def unit_price_display(self):
        return f"R$ {self.unit_price:.2f}"

    @property
    def is_combo(self):
        return self.product.is_combo

    @property
    def included_items(self):
        if not self.is_combo:
            return []
        return self.product.items.all()

    @property
    def unit_label(self):
        return "unidade" if self.quantity == 1 else "unidades"

    @property
    def display(self):
        return f"{self.quantity} {self.unit_label} de {self.product_name_snapshot}"

    @property
    def catalog_reference(self):
        return self.product.product_reference
