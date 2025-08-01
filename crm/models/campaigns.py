# crm/models/campaigns.py
import uuid
from django.db import models
from django.utils import timezone
from django.utils.html import format_html
from django.conf import settings


class Campaign(models.Model):
    STATUS_CHOICES = [
        ("draft", "Rascunho"),
        ("scheduled", "Agendada"),
        ("sent", "Enviada"),
        ("cancelled", "Cancelada"),
    ]

    CHANNEL_CHOICES = [
        ("whatsapp", "WhatsApp"),
        ("email", "Email"),
        ("sms", "SMS"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField("Nome da Campanha", max_length=100)
    description = models.TextField("Descrição", blank=True)
    scheduled_date = models.DateField("Data de envio", null=True, blank=True)
    status = models.CharField("Status", max_length=20, choices=STATUS_CHOICES, default="draft")
    channel = models.CharField("Canal", max_length=20, choices=CHANNEL_CHOICES)
    message = models.TextField("Mensagem a ser enviada")
    target_segment = models.CharField("Segmento alvo", max_length=100, blank=True)
    executed_at = models.DateTimeField("Enviada em", null=True, blank=True)
    executed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Usuário que disparou"
    )
    created_at = models.DateTimeField("Criada em", auto_now_add=True)

    class Meta:
        verbose_name = "Campanha de Marketing"
        verbose_name_plural = "Campanhas de Marketing"
        ordering = ["-scheduled_date"]

    def __str__(self):
        return f"{self.name} ({self.get_status_display()})"

    # ----------------------------------
    # Funções auxiliares estratégicas
    # ----------------------------------

    @property
    def channel_icon(self):
        return {
            "whatsapp": "📱",
            "email": "✉️",
            "sms": "📨",
        }.get(self.channel, "❔")

    @property
    def status_badge(self):
        cores = {
            "draft": "#6c757d",      # cinza
            "scheduled": "#007bff",  # azul
            "sent": "#28a745",       # verde
            "cancelled": "#dc3545",  # vermelho
        }
        return format_html(
            '<span class="badge" style="background-color:{};">{}</span>',
            cores.get(self.status, "#999"),
            self.get_status_display()
        )

    @property
    def is_future(self):
        return self.scheduled_date and self.scheduled_date > timezone.localdate()

    @property
    def is_sent(self):
        return self.status == "sent"

    @property
    def was_sent_today(self):
        return self.executed_at and self.executed_at.date() == timezone.localdate()

    @property
    def short_message(self):
        return self.message[:60] + "..." if len(self.message) > 60 else self.message

    @property
    def segment_or_default(self):
        return self.target_segment or "Todos os clientes"

    @property
    def days_until_send(self):
        if self.scheduled_date:
            delta = (self.scheduled_date - timezone.localdate()).days
            if delta == 0:
                return "Hoje"
            elif delta > 0:
                return f"Em {delta} dia(s)"
            else:
                return f"{abs(delta)} dia(s) atrás"
        return "Não agendada"
