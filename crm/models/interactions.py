# crm/models/interactions.py
import uuid
from django.db import models
from django.utils import timezone
from django.utils.html import format_html
from django.conf import settings


class CustomerInteraction(models.Model):
    INTERACTION_TYPES = [
        ("whatsapp", "WhatsApp"),
        ("email", "Email"),
        ("call", "Ligação"),
        ("visit", "Visita na loja"),
        ("event", "Evento"),
        ("other", "Outro"),
    ]

    ORIGIN_CHOICES = [
        ("inbound", "Cliente entrou em contato"),
        ("outbound", "Empresa iniciou contato"),
    ]

    OUTCOME_CHOICES = [
        ("resolved", "Resolvido"),
        ("follow_up", "Necessita retorno"),
        ("escalated", "Escalonado"),
        ("closed", "Encerrado"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    customer = models.ForeignKey("customers.Customer", on_delete=models.CASCADE, related_name="interactions")
    type = models.CharField("Tipo", max_length=20, choices=INTERACTION_TYPES)
    origin = models.CharField("Origem", max_length=20, choices=ORIGIN_CHOICES, default="inbound")
    outcome = models.CharField("Resultado", max_length=20, choices=OUTCOME_CHOICES, default="follow_up")
    date = models.DateTimeField("Data da Interação", default=timezone.now)
    summary = models.CharField("Resumo", max_length=200)
    details = models.TextField("Detalhes", blank=True)
    staff_user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Usuário responsável"
    )
    attachment = models.FileField("Anexo", upload_to="interactions/", blank=True, null=True)

    class Meta:
        verbose_name = "Interação com Cliente"
        verbose_name_plural = "Interações com Clientes"
        ordering = ["-date"]

    def __str__(self):
        return f"{self.customer.name} ({self.get_type_display()} em {self.date.date()})"

    # ------------------------------
    # Funções auxiliares estratégicas
    # ------------------------------

    @property
    def icon(self):
        icons = {
            "whatsapp": "📱",
            "email": "✉️",
            "call": "📞",
            "visit": "🏪",
            "event": "🎉",
            "other": "📝",
        }
        return icons.get(self.type, "❔")

    @property
    def type_badge(self):
        color = {
            "whatsapp": "#25D366",
            "email": "#007bff",
            "call": "#17a2b8",
            "visit": "#ffc107",
            "event": "#6f42c1",
            "other": "#6c757d",
        }.get(self.type, "#999")
        return format_html(
            '<span class="badge" style="background-color:{};">{} {}</span>',
            color,
            self.icon,
            self.get_type_display()
        )

    @property
    def origin_display(self):
        return dict(self.ORIGIN_CHOICES).get(self.origin, "Desconhecida")

    @property
    def outcome_display(self):
        return dict(self.OUTCOME_CHOICES).get(self.outcome, "Desconhecido")

    @property
    def attachment_link(self):
        if self.attachment:
            return format_html('<a href="{}" target="_blank">📎 Ver Anexo</a>', self.attachment.url)
        return "—"

    @property
    def short_summary(self):
        return self.summary if len(self.summary) <= 40 else self.summary[:37] + "..."

    @property
    def days_since_interaction(self):
        delta = (timezone.now().date() - self.date.date()).days
        if delta == 0:
            return "Hoje"
        elif delta == 1:
            return "Ontem"
        return f"{delta} dias atrás"
