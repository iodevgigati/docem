import uuid
from decimal import Decimal
from datetime import timedelta
from django.db import models
from django.utils import timezone
from simple_history.models import HistoricalRecords
from commons.enums import UnitOfMeasureEnum
from supplies.models import SupplyItem, SupplyBatch
from functools import cached_property
from io import BytesIO
from django.db import models
from django.utils.html import format_html
from django.core.files.base import ContentFile
import qrcode
from django.urls import reverse
# -------------------------------
# Localização física do estoque
# -------------------------------
import uuid
from django.db import models
from decimal import Decimal, ROUND_HALF_UP

class StockLocationType(models.TextChoices):
    ROOM = "sala", "Sala"
    SHELF = "prateleira", "Prateleira"
    FREEZER = "freezer", "Freezer"
    COOLER = "refrigerado", "Refrigerado"
    OUTDOOR = "externo", "Externo"

class StockLocation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    code = models.CharField("Código do Local", max_length=20, unique=True, blank=True, editable=False)
    name = models.CharField("Nome", max_length=100)
    description = models.TextField("Descrição", blank=True)

    type = models.CharField("Tipo", max_length=20, choices=StockLocationType.choices, default=StockLocationType.SHELF)
    responsible = models.CharField("Responsável", max_length=100, blank=True)
    tags = models.CharField("Tags", max_length=200, blank=True)
    reference = models.CharField("Referência Física", max_length=100, blank=True)

    qr_code_image = models.ImageField("QR Code", upload_to="qr_codes/locations/", blank=True, null=True)
    capacity_m3 = models.DecimalField("Capacidade (m³)", max_digits=10, decimal_places=2, null=True, blank=True)
    last_audit_date = models.DateField("Última Auditoria", null=True, blank=True)
    has_expired_items = models.BooleanField("Contém itens expirados", default=False, db_index=True)



    is_active = models.BooleanField("Ativo", default=True)
    created_at = models.DateTimeField("Criado em", auto_now_add=True)
    updated_at = models.DateTimeField("Atualizado em", auto_now=True)

    class Meta:
        verbose_name = "Local de Estoque"
        verbose_name_plural = "Locais de Estoque"
    
    @property
    def occupancy_percentage(self) -> float | None:
        """Retorna a porcentagem de ocupação da capacidade do local."""
        if self.capacity_m3 is None or self.capacity_m3 <= 0:
            return None
        try:
            percent = (self.current_occupancy / self.capacity_m3) * 100
            return float(Decimal(percent).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))
        except (ZeroDivisionError, TypeError):
            return None

    def __str__(self):
        return f"{self.code} - {self.name}"

    def save(self, *args, **kwargs):
        if not self.code or self.code == "TEMP":
            total = StockLocation.objects.count() + 1
            self.code = f"LOC-{total:03d}"

        if not self.qr_code_image:
            qr = qrcode.make(self.code)
            stream = BytesIO()
            qr.save(stream, format="PNG")
            filename = f"{self.code}.png"
            self.qr_code_image.save(filename, ContentFile(stream.getvalue()), save=False)
    
        self.has_expired_items = StockItem.objects.filter(location=self, is_expired=True).exists()

        super().save(*args, **kwargs)

    def audit_status_display(self):
        if not self.last_audit_date:
            return "Nunca auditado"
        days = (timezone.now().date() - self.last_audit_date).days
        return f"{days} dias desde última auditoria"


    def needs_audit(self):
        if self.last_audit_date:
            return self.last_audit_date < timezone.now().date() - timedelta(days=180)
        return True

    def qr_code_preview(self):
        if self.qr_code_image:
            return format_html('<img src="{}" width="100" height="100" style="border:1px solid #ccc;" />', self.qr_code_image.url)
        return "-"
    qr_code_preview.short_description = "QR Code"

    def current_occupancy(self):
        return sum(item.quantity for item in self.stockitem_set.all())



    def average_item_turnover_days(self):
        from django.db.models import Avg
        from stock.models import StockItem
        avg = StockItem.objects.filter(location=self).aggregate(Avg("days_to_expire"))
        return round(avg["days_to_expire__avg"], 1) if avg["days_to_expire__avg"] else None

    def last_movement_date(self):
        from stock.models import StockMovement
        last = StockMovement.objects.filter(destination_location=self).order_by("-date").first()
        return last.date if last else None

    def check_for_expired_items(self):
        return StockItem.objects.filter(location=self, is_expired=True).exists()


    def as_dict(self):
        return {
            "id": str(self.id),
            "code": self.code,
            "name": self.name,
            "type": self.get_type_display(),
            "responsible": self.responsible,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
        }

    def item_count_by_supply_category(self):
        from supplies.models import SupplyCategory
        from stock.models import StockItem
        from collections import Counter

        itens = StockItem.objects.filter(location=self).select_related("supply_item")
        categories = [item.supply_item.category for item in itens if item.supply_item and item.supply_item.category]
        return dict(Counter(categories))
    
    def get_absolute_url(self):
        return reverse("admin:stock_stocklocation_change", args=[str(self.id)])
    
    def critical_status(self):
        if self.has_expired_items:
            return "⚠️ Itens vencidos"
        if self.needs_audit():
            return "📋 Auditoria pendente"
        return "✅ OK"

    
    def occupancy_level(self):
        percent = self.occupancy_percentage or 0
        if percent >= 90:
            return "cheio"
        elif percent >= 50:
            return "médio"
        elif percent > 0:
            return "baixo"
        return "vazio"

    def days_to_full_capacity(self):
        from stock.models import StockItem
        avg_usage = StockItem.objects.filter(location=self).aggregate(Avg("average_daily_usage"))["average_daily_usage__avg"]
        remaining_space = max((self.capacity_m3 or 0) - self.current_occupancy(), 0)
        return round(remaining_space / avg_usage, 1) if avg_usage else None
    
    @property
    def is_over_occupied(self):
        return (self.occupancy_percentage or 0) > 90
    
    @property
    def has_items_expiring_soon(self):
        """
        Verifica se há itens com validade próxima (nos próximos 7 dias).
        """
        from stock.models import StockItem
        from datetime import timedelta
        limite = timezone.now().date() + timedelta(days=7)
        return StockItem.objects.filter(
            location=self,
            supply_batch__expiration_date__range=(timezone.now().date(), limite)
        ).exists()



    def summary(self):
        return f"{self.code} ({self.get_type_display()}) • {self.current_occupancy()} itens • {self.occupancy_percentage}% cheio"




# ---------------------------------------
# Item armazenado (vinculado a lote)
# ---------------------------------------
class StockItem(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    supply_item = models.ForeignKey(
        SupplyItem,
        on_delete=models.CASCADE,
        verbose_name="Item de Insumo",
        related_name="stock_items",
        null=True,
        blank=True,
    )

    supply_batch = models.ForeignKey(
        SupplyBatch,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Lote de Insumo",
        related_name="stock_items"
    )

    location = models.ForeignKey(
        StockLocation,
        on_delete=models.CASCADE,
        related_name="stock_items",
        verbose_name="Local de Armazenamento"
    )

    quantity = models.DecimalField("Quantidade Atual", max_digits=10, decimal_places=2)
    unit_of_measure = models.CharField("Unidade", max_length=16, choices=UnitOfMeasureEnum.choices)

    production_batch = models.ForeignKey(
        "production.ProductionBatch",
        on_delete=models.SET_NULL,
        null=True, blank=True,
        verbose_name="Lote de Produção"
    )

    is_expired = models.BooleanField("Está vencido", default=False, db_index=True)


    created_at = models.DateTimeField("Criado em", auto_now_add=True)
    updated_at = models.DateTimeField("Atualizado em", auto_now=True)

    class Meta:
        verbose_name = "Estoque"
        verbose_name_plural = "Estoques"
        unique_together = ("supply_batch", "location")  # 🔐 garante que não haja duplicidade de lote em local
        ordering = ["supply_item__name", "supply_batch__expiration_date"]

    def save(self, *args, **kwargs):
        if self.supply_batch and self.supply_batch.expiration_date:
            self.is_expired = self.supply_batch.expiration_date < timezone.now().date()
        else:
            self.is_expired = False
        super().save(*args, **kwargs)



    # ----------- Propriedades auxiliares -----------

    @property
    def batch_code(self):
        return self.supply_batch.batch_code if self.supply_batch else ""

    @property
    def expiration_date(self):
        return self.supply_batch.expiration_date if self.supply_batch else None

    @property
    def is_expiring_soon(self):
        return self.expiration_date and 0 <= self.days_to_expire <= 7

    @property
    def days_to_expire(self):
        if not self.expiration_date:
            return None
        return (self.expiration_date - timezone.now().date()).days

    @property
    def total_movements(self):
        return self.movements.count()

    @property
    def last_movement_date(self):
        last = self.movements.order_by("-date").first()
        return last.date if last else None

    @property
    def total_in(self):
        return self.movements.filter(
            movement_type__in=[
                StockMovementType.INBOUND, StockMovementType.PRODUCTION_OUTPUT
            ]
        ).aggregate(total=models.Sum("quantity"))["total"] or Decimal("0.00")

    @property
    def total_out(self):
        return self.movements.filter(
            movement_type__in=[
                StockMovementType.OUTBOUND, StockMovementType.PRODUCTION_INPUT
            ]
        ).aggregate(total=models.Sum("quantity"))["total"] or Decimal("0.00")

    @property
    def average_daily_usage(self):
        recent_outs = self.movements.filter(
            movement_type__in=[
                StockMovementType.OUTBOUND, StockMovementType.PRODUCTION_INPUT
            ],
            date__gte=timezone.now() - timezone.timedelta(days=30)
        )
        total_used = sum(m.quantity for m in recent_outs)
        return total_used / Decimal("30.0") if total_used else Decimal("0.00")

    @property
    def estimated_days_remaining(self):
        avg = self.average_daily_usage
        return int(self.quantity / avg) if avg > 0 else None

    @property
    def stock_status(self):
        if self.is_expired:
            return "VENCIDO"
        elif self.is_expiring_soon:
            return "EXPIRANDO"
        elif self.quantity <= 0:
            return "EM FALTA"
        elif self.is_low_stock:
            return "EM ALERTA"
        return "OK"

    @property
    def is_low_stock(self):
        threshold = getattr(self, "threshold", None)
        if threshold and threshold.alert_enabled:
            return self.quantity < threshold.min_quantity
        return self.quantity < Decimal("5.0")  # fallback padrão

    def recalculate_stock(self):
        self.quantity = self.total_in - self.total_out
        self.save()
    
    @cached_property
    def resolved_supply_item(self):
        """Fallback inteligente para obter supply_item via supply_batch se não estiver definido diretamente."""
        return self.supply_item or (self.supply_batch.supply_item if self.supply_batch else None)

    @cached_property
    def effective_unit(self):
        """Unidade de medida resolvida: campo direto ou herdado do item de insumo."""
        return self.unit_of_measure or (
            self.supply_item.unit_of_measure if self.supply_item else None
        )

    @cached_property
    def object_name(self):
        """Nome amigável do item para uso em exibições e logs."""
        item = self.resolved_supply_item
        return item.name if item else "-"

    def __str__(self):
        return f"{self.object_name} | {self.batch_code} | {self.quantity} {self.effective_unit} @ {self.location}"




# -------------------------
# Tipos de movimentação
# -------------------------
class StockMovementType(models.TextChoices):
    INBOUND = "entrada", "Entrada"
    OUTBOUND = "saida", "Saída"
    TRANSFER = "transferencia", "Transferência"
    ADJUSTMENT = "ajuste", "Ajuste"
    PRODUCTION_INPUT = "insumo_producao", "Produção"
    PRODUCTION_OUTPUT = "producao_final", "Produto Acabado"


# -------------------------
# Motivo de Ajuste
# -------------------------
class StockAdjustmentReason(models.TextChoices):
    INVENTORY_ERROR = "erro_inventario", "Erro de Inventário"
    DAMAGE = "avaria", "Avaria"
    THEFT = "furto", "Furto"
    SAMPLE = "amostra", "Amostra Técnica"
    ADMIN_EDIT = "ajuste_admin", "Ajuste Manual via Admin"
    OTHER = "outro", "Outro"

from django.core.exceptions import ValidationError

class StockMovement(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    stock_item = models.ForeignKey(StockItem, on_delete=models.CASCADE, related_name="movements")
    movement_type = models.CharField("Tipo de movimento", max_length=32, choices=StockMovementType.choices)
    quantity = models.DecimalField("Quantidade", max_digits=10, decimal_places=2)
    date = models.DateTimeField("Data", default=timezone.now)
    adjustment_reason = models.CharField("Motivo de ajuste", max_length=32, choices=StockAdjustmentReason.choices, blank=True, null=True)

    source_location = models.ForeignKey(
        StockLocation, on_delete=models.SET_NULL, null=True, blank=True, related_name="source_movements"
    )
    destination_location = models.ForeignKey(
        StockLocation, on_delete=models.SET_NULL, null=True, blank=True, related_name="destination_movements"
    )

    reference = models.CharField("Referência externa", max_length=100, blank=True)
    notes = models.TextField("Observações", blank=True)

    production_order = models.ForeignKey(
        "production.ProductionOrder",
        on_delete=models.SET_NULL, null=True, blank=True,
        verbose_name="Ordem de Produção Relacionada"
    )

    created_at = models.DateTimeField("Criado em", auto_now_add=True)
    updated_at = models.DateTimeField("Atualizado em", auto_now=True)
    history = HistoricalRecords()
    before_quantity = models.DecimalField("Estoque Antes", max_digits=10, decimal_places=2, null=True, blank=True)
    after_quantity = models.DecimalField("Estoque Depois", max_digits=10, decimal_places=2, null=True, blank=True)

    class Meta:
        verbose_name = "Movimentação de Estoque"
        verbose_name_plural = "Movimentações de Estoque"
        ordering = ["-date"]

    def __str__(self):
        return f"{self.get_movement_type_display()} de {self.quantity} {self.stock_item.unit_of_measure} - {self.stock_item.object_name}"

    # ---------------------------
    # Validações e Propriedades
    # ---------------------------

    @property
    def is_inbound(self):
        return self.movement_type in [
            StockMovementType.INBOUND,
            StockMovementType.PRODUCTION_OUTPUT
        ]

    @property
    def is_outbound(self):
        return self.movement_type in [
            StockMovementType.OUTBOUND,
            StockMovementType.PRODUCTION_INPUT,
            StockMovementType.TRANSFER
        ]

    def clean(self):
        super().clean()
        if self.is_outbound and self.stock_item:
            available_qty = self.stock_item.quantity
            if self.quantity > available_qty:
                raise ValidationError({
                    "quantity": (
                        f"Quantidade de saída ({self.quantity}) "
                        f"excede o estoque disponível ({available_qty})."
                    )
                })

    def save(self, *args, **kwargs):
        if not self.pk and self.stock_item:  # somente no create
            self.before_quantity = self.stock_item.quantity
        super().save(*args, **kwargs)
        if self.stock_item:
            self.after_quantity = self.stock_item.quantity
            StockMovement.objects.filter(pk=self.pk).update(after_quantity=self.after_quantity)


    @property
    def location_display(self):
        if self.source_location and self.destination_location:
            return f"{self.source_location.name} → {self.destination_location.name}"
        elif self.source_location:
            return f"{self.source_location.name} → [Saída]"
        elif self.destination_location:
            return f"[Entrada] → {self.destination_location.name}"
        return "-"

    @property
    def movement_summary(self):
        return f"{self.date.date()} | {self.get_movement_type_display()} | {self.quantity} | Estoque atual: {self.stock_item.quantity}"



# ----------------------------------
# Alerta mínimo de estoque
# ----------------------------------
class StockThreshold(models.Model):
    supply_item = models.OneToOneField(
        SupplyItem,
        on_delete=models.CASCADE,
        related_name="threshold",
        verbose_name="Item de Insumo",
        null=True,
        blank=True,
    )
    min_quantity = models.DecimalField("Quantidade mínima", max_digits=10, decimal_places=2)
    alert_enabled = models.BooleanField("Alerta Ativo", default=True)

    class Meta:
        verbose_name = "Alerta de Estoque"
        verbose_name_plural = "Alertas de Estoque"

    def __str__(self):
        return f"Alerta para {self.supply_item.name} ({self.min_quantity})"
