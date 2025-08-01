# crm/models/sales.py
import uuid
from django.db import models
from django.contrib.auth import get_user_model
from django.utils.timezone import now
from django.utils.html import format_html

User = get_user_model()


class SalesFunnel(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField("Nome do Funil", max_length=100)
    description = models.TextField("Descrição", blank=True)
    is_active = models.BooleanField("Ativo", default=True)

    class Meta:
        verbose_name = "Funil de Vendas"
        verbose_name_plural = "Funis de Vendas"
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def total_stages(self):
        return self.stages.count()

    @property
    def total_deals(self):
        return self.deals.count()

    @property
    def total_won_deals(self):
        return self.deals.filter(is_won=True).count()

    @property
    def conversion_rate(self):
        total = self.total_deals
        if total == 0:
            return 0
        return round((self.total_won_deals / total) * 100, 2)

    def conversion_rate_display(self):
        return f"{self.conversion_rate:.1f}%"


class FunnelStage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    funnel = models.ForeignKey(SalesFunnel, on_delete=models.CASCADE, related_name="stages")
    name = models.CharField("Nome do Estágio", max_length=50)
    order = models.PositiveIntegerField("Ordem", help_text="Define a posição no funil")
    is_won = models.BooleanField("Ganho", default=False)
    is_lost = models.BooleanField("Perdido", default=False)

    class Meta:
        verbose_name = "Estágio do Funil"
        verbose_name_plural = "Estágios do Funil"
        ordering = ["funnel", "order"]

    def __str__(self):
        return f"{self.funnel.name} – {self.name}"

    @property
    def type_display(self):
        if self.is_won:
            return "Ganho"
        elif self.is_lost:
            return "Perdido"
        return "Intermediário"

    @property
    def deal_count(self):
        return self.deals.count()

    @property
    def color_badge(self):
        if self.is_won:
            return format_html('<span class="badge bg-success">Ganho</span>')
        elif self.is_lost:
            return format_html('<span class="badge bg-danger">Perdido</span>')
        return format_html('<span class="badge bg-info">Em andamento</span>')


class Deal(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    customer = models.ForeignKey("customers.Customer", on_delete=models.CASCADE, related_name="deals")
    title = models.CharField("Título da Oportunidade", max_length=100)
    funnel = models.ForeignKey(SalesFunnel, on_delete=models.PROTECT, related_name="deals")
    current_stage = models.ForeignKey(FunnelStage, on_delete=models.PROTECT, related_name="deals")
    estimated_value = models.DecimalField("Valor Estimado", max_digits=10, decimal_places=2, null=True, blank=True)
    probability = models.PositiveIntegerField("Probabilidade de Fechamento (%)", default=0)
    responsible = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Responsável")
    created_at = models.DateTimeField("Criado em", auto_now_add=True)
    updated_at = models.DateTimeField("Atualizado em", auto_now=True)
    closed_at = models.DateTimeField("Concluído em", null=True, blank=True)
    is_won = models.BooleanField("Fechado com sucesso?", null=True, blank=True)

    class Meta:
        verbose_name = "Oportunidade (Deal)"
        verbose_name_plural = "Oportunidades (Deals)"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["customer"]),
            models.Index(fields=["current_stage"]),
        ]

    def __str__(self):
        return self.title

    @property
    def is_closed(self):
        return self.is_won is not None

    @property
    def status_display(self):
        if self.is_won is True:
            return "Ganho"
        elif self.is_won is False:
            return "Perdido"
        return "Em andamento"

    @property
    def status_badge(self):
        if self.is_won is True:
            return format_html('<span class="badge bg-success">Ganho</span>')
        elif self.is_won is False:
            return format_html('<span class="badge bg-danger">Perdido</span>')
        return format_html('<span class="badge bg-warning text-dark">Aberto</span>')

    @property
    def deal_age_days(self):
        ref = self.closed_at or now()
        return (ref - self.created_at).days

    @property
    def stage_name(self):
        return self.current_stage.name if self.current_stage else "---"

    @property
    def expected_revenue(self):
        if self.estimated_value and self.probability:
            return round(self.estimated_value * (self.probability / 100), 2)
        return 0.00

    @property
    def is_overdue(self):
        return self.is_closed is False and self.created_at.date() < now().date()

    @property
    def deal_age_display(self):
        days = self.deal_age_days
        if days == 0:
            return "Hoje"
        elif days == 1:
            return "Ontem"
        return f"{days} dias atrás"
