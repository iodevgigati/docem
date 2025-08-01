import uuid
from decimal import Decimal
from django.conf import settings
from django.db import models
from django.utils import timezone
from simple_history.models import HistoricalRecords
from commons.enums import UnitOfMeasureEnum
from django.db.models import Avg
from django.db.models import Count
from django.utils.timezone import now
from django.utils.html import format_html
from django.urls import reverse



# ----------------------------------------
# ENUMS
# ----------------------------------------
class ProductionOrderStatus(models.TextChoices):
    PLANNED = "planejada", "Planejada"
    IN_PROGRESS = "em_execucao", "Em execução"
    COMPLETED = "concluida", "Concluída"
    CANCELLED = "cancelada", "Cancelada"


class ProductionStepType(models.TextChoices):
    PREPARE_MASS = "massa", "Preparar Massa"
    BAKE = "assar", "Assar"
    FILL = "rechear", "Rechear"
    COVER = "cobrir", "Cobrir/Decorar"
    PACKAGE = "embalar", "Embalar"
    OTHER = "outro", "Outro"


class ProductionOrderType(models.TextChoices):
    FINAL_PRODUCT = "final", "Produto Final"
    INTERMEDIATE = "intermediario", "Produto Intermediário"


# ----------------------------------------
# PRODUTO INTERMEDIÁRIO (massa crua etc.)
# ----------------------------------------
class IntermediateProduct(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField("Nome", max_length=100)
    description = models.TextField("Descrição", blank=True)
    category = models.CharField("Categoria", max_length=64)  # Ex: massa, pastel, torta
    unit_of_measure = models.CharField("Unidade", max_length=16, choices=UnitOfMeasureEnum.choices)
    is_active = models.BooleanField("Ativo", default=True)
    created_at = models.DateTimeField("Criado em", auto_now_add=True)

    class Meta:
        verbose_name = "Produto Intermediário"
        verbose_name_plural = "Produtos Intermediários"
        ordering = ["name"]

    def __str__(self):
        return self.name
    
    @property
    def stock_quantity(self):
        from stock.models import StockItem
        from django.db.models import Sum
        from production.models import ProductionBatch

        # Filtra todos os lotes que pertencem a esta produção intermediária
        batches = ProductionBatch.objects.filter(order__intermediate_product=self)
        return StockItem.objects.filter(production_batch__in=batches).aggregate(
            total=Sum("quantity")
        )["total"] or 0

    
    @property
    def formatted_stock_badge(self):
        try:
            color = "#28a745" if self.stock_quantity > 0 else "#dc3545"
            return format_html(
                '<span style="background:{};color:white;padding:3px 8px;border-radius:6px;">{} {}</span>',
                color,
                self.stock_quantity,
                self.get_unit_of_measure_display()
            )
        except Exception as e:
            return format_html('<span style="color:#dc3545;">Erro: {}</span>', str(e))




    @property
    def is_in_stock(self):
        return self.stock_quantity > 0



# ----------------------------------------
# ORDEM DE PRODUÇÃO
# ----------------------------------------
class ProductionOrder(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    production_type = models.CharField("Tipo de Produção", max_length=32, choices=ProductionOrderType.choices, default=ProductionOrderType.FINAL_PRODUCT)
    
    # Produto alvo
    cake = models.ForeignKey("cakes.Cake", on_delete=models.CASCADE, null=True, blank=True)
    intermediate_product = models.ForeignKey("production.IntermediateProduct", on_delete=models.SET_NULL, null=True, blank=True)

    quantity = models.PositiveIntegerField("Quantidade a produzir")
    scheduled_date = models.DateField("Data programada")
    status = models.CharField("Status", max_length=32, choices=ProductionOrderStatus.choices, default=ProductionOrderStatus.PLANNED)

    responsible = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Responsável")
    started_at = models.DateTimeField("Início da produção", null=True, blank=True)
    finished_at = models.DateTimeField("Conclusão da produção", null=True, blank=True)

    produced_quantity = models.PositiveIntegerField("Quantidade produzida", null=True, blank=True)
    waste_quantity = models.PositiveIntegerField("Perda", null=True, blank=True)
    rework_quantity = models.PositiveIntegerField("Retrabalho", null=True, blank=True)

    notes = models.TextField("Observações", blank=True)
    created_at = models.DateTimeField("Criado em", auto_now_add=True)
    updated_at = models.DateTimeField("Atualizado em", auto_now=True)
    history = HistoricalRecords()

    class Meta:
        verbose_name = "Ordem de Produção"
        verbose_name_plural = "Ordens de Produção"
        ordering = ["-scheduled_date"]

    def __str__(self):
        return f"{self.display_product} x{self.quantity} - {self.scheduled_date} ({self.get_status_display()})"

    @property
    def display_product(self):
        return self.cake.name if self.production_type == ProductionOrderType.FINAL_PRODUCT else self.intermediate_product.name

    @property
    def is_overdue(self):
        return self.status in [ProductionOrderStatus.PLANNED, ProductionOrderStatus.IN_PROGRESS] and self.scheduled_date < timezone.now().date()

    @property
    def is_today(self):
        return self.scheduled_date == timezone.now().date()

    @property
    def is_completed(self):
        return self.status == ProductionOrderStatus.COMPLETED

    @property
    def is_delayed(self):
        return not self.is_completed and self.scheduled_date < timezone.now().date()

    @property
    def has_started(self):
        return self.started_at is not None

    @property
    def is_active(self):
        return self.status == ProductionOrderStatus.IN_PROGRESS

    @property
    def production_duration_seconds(self):
        if self.started_at and self.finished_at:
            return int((self.finished_at - self.started_at).total_seconds())
        return 0


    @property
    def yield_percentage(self):
        if not self.quantity:
            return None
        return round((self.produced_quantity or 0) / self.quantity * 100, 2)

    @property
    def progress_percentage(self):
        if not self.quantity:
            return 0
        return min(round((self.produced_quantity or 0) / self.quantity * 100, 2), 100)

    @property
    def total_steps(self):
        return self.steps.count()

    @property
    def completed_steps(self):
        return self.steps.filter(is_completed=True).count()

    @property
    def steps_progress_percentage(self):
        if self.total_steps == 0:
            return 0
        return round(self.completed_steps / self.total_steps * 100, 2)

    @property
    def has_batches(self):
        return self.batches.exists()
    
    @property
    def is_late_and_active(self):
        return self.is_delayed and self.status in [ProductionOrderStatus.PLANNED, ProductionOrderStatus.IN_PROGRESS]

    @property
    def formatted_status_badge(self):
        color = {
            "planejada": "#007bff",        # azul
            "em_execucao": "#ffc107",      # amarelo
            "concluida": "#28a745",        # verde
            "cancelada": "#dc3545",        # vermelho
        }.get(self.status, "#6c757d")
        return format_html(
            '<span style="color:white;background-color:{};padding:4px 8px;border-radius:8px;font-size:12px;">{}</span>',
            color, self.get_status_display()
        )

    @property
    def days_to_due(self):
        return (self.scheduled_date - timezone.now().date()).days

    @property
    def is_due_today(self):
        return self.scheduled_date == timezone.now().date()

    @property
    def batch_count(self):
        return self.batches.count()

    @property
    def total_production_time(self):
        total = sum(batch.duration_minutes or 0 for batch in self.batches.all())
        return total

    @property
    def steps_pending(self):
        return self.steps.filter(is_completed=False).count()

    @property
    def efficiency_score(self):
        """
        Índice de eficiência: quanto da meta foi entregue com relação à quantidade planejada.
        """
        if not self.quantity or not self.produced_quantity:
            return 0
        return round((self.produced_quantity / self.quantity) * 100, 2)
    
    @classmethod
    def total_produced_this_month(cls):
        today = timezone.now().date()
        return cls.objects.filter(
            finished_at__month=today.month,
            finished_at__year=today.year,
            status=ProductionOrderStatus.COMPLETED
        ).aggregate(total=models.Sum("produced_quantity"))["total"] or 0
    
    def get_absolute_url(self):
        return reverse("admin:production_productionorder_change", args=[str(self.pk)])
    
    
    
    


# ----------------------------------------
# ETAPAS DA PRODUÇÃO
# ----------------------------------------
class ProductionStep(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey(ProductionOrder, on_delete=models.CASCADE, related_name="steps")
    step_type = models.CharField("Etapa", max_length=32, choices=ProductionStepType.choices)
    description = models.TextField("Descrição", blank=True)

    started_at = models.DateTimeField("Início", null=True, blank=True)
    finished_at = models.DateTimeField("Conclusão", null=True, blank=True)
    duration_minutes = models.PositiveIntegerField("Duração (min)", null=True, blank=True)

    responsible = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Responsável")
    is_completed = models.BooleanField("Concluída", default=False)

    class Meta:
        verbose_name = "Etapa da Produção"
        verbose_name_plural = "Etapas da Produção"
        ordering = ["step_type", "started_at"]

    def __str__(self):
        return f"{self.get_step_type_display()} ({self.order})"

    def save(self, *args, **kwargs):
        if self.started_at and self.finished_at and not self.duration_minutes:
            delta = self.finished_at - self.started_at
            self.duration_minutes = int(delta.total_seconds() / 60)
        super().save(*args, **kwargs)
    
    @property
    def formatted_status_badge(self):
        from django.utils.html import format_html
        cor = "#28a745" if self.is_completed else "#ffc107" if self.started_at else "#6c757d"
        texto = self.status_label
        return format_html(
            '<span style="color:white;background:{};padding:3px 8px;border-radius:6px;">{}</span>',
            cor, texto
        )
    

    @property
    def is_late(self):
        return not self.is_completed and self.started_at and self.started_at.date() < timezone.now().date()

    @property
    def status_label(self):
        if self.is_completed:
            return "Concluída"
        elif self.started_at:
            return "Em Execução"
        return "Pendente"
    
    @property
    def is_pending(self):
        return not self.is_completed and not self.started_at

    @property
    def is_in_progress(self):
        return self.started_at and not self.finished_at

    @property
    def duration_display(self):
        return f"{self.duration_minutes} min" if self.duration_minutes else "-"
    
    @classmethod
    def average_duration_by_step_type(cls):
        return cls.objects.values("step_type").annotate(avg_duration=Avg("duration_minutes"))
    
    @classmethod
    def count_by_type(cls):
        return cls.objects.values("production_type").annotate(total=Count("id"))


# ----------------------------------------
# LOTE FÍSICO DE PRODUÇÃO
# ----------------------------------------
class ProductionBatch(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey(ProductionOrder, on_delete=models.CASCADE, related_name="batches")
    batch_code = models.CharField("Código do lote", max_length=50)
    produced_quantity = models.PositiveIntegerField("Quantidade produzida", default=0)

    started_at = models.DateTimeField("Início", auto_now_add=True)
    finished_at = models.DateTimeField("Conclusão", null=True, blank=True)

    responsible = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Responsável")
    notes = models.TextField("Observações", blank=True)

    class Meta:
        verbose_name = "Lote de Produção"
        verbose_name_plural = "Lotes de Produção"
        ordering = ["-started_at"]

    def __str__(self):
        return f"Lote {self.batch_code} - {self.order.display_product}"

    @property
    def duration_minutes(self):
        if self.started_at and self.finished_at:
            delta = self.finished_at - self.started_at
            return int(delta.total_seconds() / 60)
        return None

    @property
    def is_open(self):
        return self.finished_at is None
    
    @property
    def is_delayed(self):
        return not self.finished_at and self.started_at.date() < timezone.now().date()

    @property
    def formatted_duration(self):
        if self.duration_minutes:
            h = self.duration_minutes // 60
            m = self.duration_minutes % 60
            return f"{h}h {m}min" if h else f"{m}min"
        return "-"
    
    @property
    def is_open_too_long(self):
        return self.is_open and (now() - self.started_at).total_seconds() > 6 * 3600  # 6 horas

