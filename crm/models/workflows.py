# crm/models/workflows.py
import uuid
from django.db import models
from django.utils.html import format_html
from django.utils.timezone import now


class Workflow(models.Model):
    TRIGGER_CHOICES = [
        ("new_interaction", "Nova interação com cliente"),
        ("stage_changed", "Mudança de estágio no funil"),
        ("birthday", "Aniversário do cliente"),
        ("new_order", "Novo pedido realizado"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField("Nome do Workflow", max_length=100)
    trigger = models.CharField("Gatilho", max_length=30, choices=TRIGGER_CHOICES)
    is_active = models.BooleanField("Ativo", default=True)
    description = models.TextField("Descrição", blank=True)
    created_at = models.DateTimeField("Criado em", auto_now_add=True)

    class Meta:
        verbose_name = "Workflow Automatizado"
        verbose_name_plural = "Workflows Automatizados"
        ordering = ["name"]

    def __str__(self):
        return self.name

    @property
    def trigger_display(self):
        return dict(self.TRIGGER_CHOICES).get(self.trigger, "Desconhecido")

    @property
    def total_actions(self):
        return self.actions.count()

    @property
    def is_active_badge(self):
        if self.is_active:
            return format_html('<span class="badge bg-success">Ativo</span>')
        return format_html('<span class="badge bg-secondary">Inativo</span>')

    @property
    def created_days_ago(self):
        delta = (now().date() - self.created_at.date()).days
        if delta == 0:
            return "Hoje"
        elif delta == 1:
            return "Ontem"
        return f"{delta} dias atrás"


class WorkflowAction(models.Model):
    ACTION_TYPES = [
        ("send_email", "Enviar Email"),
        ("send_whatsapp", "Enviar WhatsApp"),
        ("move_stage", "Mover para Estágio"),
        ("add_note", "Adicionar Nota ao Cliente"),
        ("assign_responsible", "Atribuir Responsável"),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    workflow = models.ForeignKey(Workflow, on_delete=models.CASCADE, related_name="actions")
    action_type = models.CharField("Tipo de Ação", max_length=30, choices=ACTION_TYPES)
    parameters = models.JSONField("Parâmetros", blank=True, default=dict)
    order = models.PositiveIntegerField("Ordem de Execução", default=0)

    class Meta:
        verbose_name = "Ação de Workflow"
        verbose_name_plural = "Ações de Workflow"
        ordering = ["workflow", "order"]

    def __str__(self):
        return f"{self.get_action_type_display()} ({self.workflow.name})"

    @property
    def action_display(self):
        return dict(self.ACTION_TYPES).get(self.action_type, "Desconhecida")

    @property
    def parameters_summary(self):
        if not self.parameters:
            return "—"
        return ", ".join(f"{k}: {v}" for k, v in self.parameters.items())

    @property
    def visual_badge(self):
        badges = {
            "send_email": "📧",
            "send_whatsapp": "📱",
            "move_stage": "➡️",
            "add_note": "📝",
            "assign_responsible": "👤",
        }
        emoji = badges.get(self.action_type, "⚙️")
        return format_html('<span class="badge bg-primary">{}</span>', emoji)
