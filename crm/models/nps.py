import uuid
from django.db import models
from django.utils import timezone
from django.utils.html import format_html
from django.contrib import admin
from django.utils.timezone import now

class NPSFeedback(models.Model):
    SCORE_CHOICES = [(i, str(i)) for i in range(0, 11)]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    customer = models.ForeignKey(
        "customers.Customer",
        on_delete=models.CASCADE,
        related_name="nps_feedbacks"
    )
    score = models.IntegerField("Nota", choices=SCORE_CHOICES, help_text="De 0 a 10")
    comment = models.TextField("Comentário (opcional)", blank=True)
    submitted_at = models.DateTimeField("Data de Envio", default=timezone.now)
    related_deal = models.ForeignKey(
        "Deal",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="nps_feedbacks",
        verbose_name="Oportunidade relacionada"
    )
    source = models.CharField(
        "Origem",
        max_length=50,
        blank=True,
        help_text="Ex: pós-compra, pós-atendimento, etc."
    )

    class Meta:
        verbose_name = "Feedback NPS"
        verbose_name_plural = "Feedbacks NPS"
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"NPS {self.score} - {self.customer.name}"

    # -----------------------------------
    # Funções auxiliares estratégicas
    # -----------------------------------

    @property
    def nps_category(self):
        """Retorna a categoria NPS com base na nota."""
        if self.score >= 9:
            return "Promotor"
        elif self.score >= 7:
            return "Neutro"
        return "Detrator"

    @property
    def age_days(self):
        """Dias desde o envio (para uso em filtros e dashboards)."""
        return (now().date() - self.submitted_at.date()).days

    @property
    def score_normalized(self):
        """Nota normalizada de 0.0 a 1.0 (para gráficos)."""
        return round(self.score / 10, 2)

    @property
    def is_promoter(self):
        return self.nps_category == "Promotor"

    @property
    def is_detractor(self):
        return self.nps_category == "Detrator"

    @property
    def is_neutral(self):
        return self.nps_category == "Neutro"

    @admin.display(description="Categoria", ordering="score")
    def category_badge(self):
        """Badge colorido para visualização no Django Admin."""
        cores = {
            "Promotor": "#28a745",
            "Neutro": "#ffc107",
            "Detrator": "#dc3545",
        }
        categoria = self.nps_category
        return format_html(
            '<span style="background:{}; padding:4px 10px; border-radius:8px; color:white;">{}</span>',
            cores.get(categoria, "#6c757d"),
            categoria
        )

    @admin.display(description="Comentário")
    def short_comment(self):
        """Resumo do comentário (máx 50 caracteres)."""
        if not self.comment:
            return "-"
        return self.comment[:50] + ("..." if len(self.comment) > 50 else "")

    @admin.display(description="Recente?")
    def is_recent_badge(self):
        """Indica se o feedback foi enviado recentemente (últimos 7 dias)."""
        dias = (now() - self.submitted_at).days
        cor = "#28a745" if dias <= 7 else "#6c757d"
        texto = "Novo" if dias <= 7 else f"{dias} dias atrás"
        return format_html(
            '<span style="background:{}; padding:3px 8px; border-radius:6px; color:white;">{}</span>',
            cor, texto
        )
