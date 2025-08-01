#order\models\order.py
import uuid
from decimal import Decimal
from django.db import models
from django.utils import timezone
from django.conf import settings
from crum import get_current_user 

class OrderStatus(models.TextChoices):
    NEW = "new", "Novo"                             # Pedido criado, mas ainda não confirmado
    CONFIRMED = "confirmed", "Confirmado"           # Pedido foi confirmado (virou orçamento/pedido)
    SCHEDULED = "scheduled", "Agendado"             # Data de entrega definida
    IN_PRODUCTION = "in_production", "Em Produção"  # Sendo produzido
    READY = "ready", "Pronto para Entrega"          # Produção finalizada
    OUT_FOR_DELIVERY = "out_for_delivery", "Saiu para Entrega"  # Motoboy saiu
    DELIVERED = "delivered", "Entregue"             # Já foi entregue
    COMPLETED = "completed", "Concluído"            # Entregue e avaliado (opcional)
    CANCELED = "canceled", "Cancelado"              # Pedido cancelado
    REFUNDED = "refunded", "Reembolsado"            # Cancelado com devolução



class PaymentMethod(models.TextChoices):
    CASH = "cash", "Dinheiro"
    PIX = "pix", "PIX"
    CREDIT_CARD = "credit_card", "Cartão de Crédito"
    DEBIT_CARD = "debit_card", "Cartão de Débito"
    BANK_TRANSFER = "bank_transfer", "Transferência Bancária"
    OTHER = "other", "Outro"

class PaymentStatus(models.TextChoices):
    PENDING = "pending", "Pendente"
    PAID = "paid", "Pago"
    PARTIAL = "partial", "Parcial"
    REFUNDED = "refunded", "Reembolsado"

class Order(models.Model):
    # ------------------------------
    # ENUMS INTERNAS DO DOMÍNIO
    # ------------------------------

    class OrderType(models.TextChoices):
        BUDGET = "budget", "Orçamento"          # A venda ainda não foi confirmada
        ORDER = "order", "Pedido Confirmado"     # Pedido fechado e confirmado

    class DeliveryMethod(models.TextChoices):
        PICKUP = "pickup", "Retirada"            # Cliente retira na loja
        DELIVERY = "delivery", "Entrega"         # Entrega feita pela doceria
        THIRD_PARTY = "third_party", "Entrega por Terceiro"  # Rappi, iFood, motoboy etc.

    # ------------------------------
    # CAMPOS BÁSICOS
    # ------------------------------

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    customer = models.ForeignKey(
        "customers.Customer",
        on_delete=models.PROTECT,
        related_name="orders",
        verbose_name="Cliente"                   # Cliente que fez o pedido
    )

    order_type = models.CharField(
        "Tipo",
        max_length=20,
        choices=OrderType.choices,
        default=OrderType.BUDGET                 # Pode começar como orçamento e ser convertido depois
    )

    delivery_method = models.CharField(
        "Forma de Entrega",
        max_length=20,
        choices=DeliveryMethod.choices,
        default=DeliveryMethod.PICKUP            # Forma padrão: retirada
    )

  
    payment_method = models.CharField(
        "Forma de Pagamento",
        max_length=30,
        choices=PaymentMethod.choices,
        default=PaymentMethod.CASH
    )

    payment_details = models.TextField("Detalhes do Pagamento", blank=True, help_text="Código PIX, nome do banco, etc.")
    scheduled_date = models.DateField("Data da Entrega", null=True, blank=True)
    scheduled_time = models.TimeField("Horário Previsto", null=True, blank=True)
    delivery_address = models.TextField("Endereço de Entrega", blank=True)  # Pode sobrescrever o endereço padrão do cliente

    # ------------------------------
    # CAMPOS DE MARKETING
    # ------------------------------

    origin = models.CharField("Origem", max_length=50, blank=True, help_text="Ex: WhatsApp, Instagram")  # Canal de entrada do pedido
    campaign = models.CharField("Campanha", max_length=50, blank=True, help_text="Cupom ou promoção aplicada")

    # ------------------------------
    # VALORES FINANCEIROS
    # ------------------------------

    total_gross = models.DecimalField("Valor Bruto", max_digits=10, decimal_places=2, default=0)
    discount = models.DecimalField("Desconto", max_digits=10, decimal_places=2, default=0)
    total_net = models.DecimalField("Valor Líquido", max_digits=10, decimal_places=2, default=0)
    paid_value = models.DecimalField("Valor Pago", max_digits=10, decimal_places=2, default=0)
    coupon_code = models.CharField(
        "Cupom Aplicado",
        max_length=50,
        blank=True,
        help_text="Código do cupom aplicado (provisório até criação do app de marketing)"
    )


    # ------------------------------
    # AUDITORIA E RASTREAMENTO
    # ------------------------------

    created_at = models.DateTimeField("Criado em", auto_now_add=True)
    updated_at = models.DateTimeField("Atualizado em", auto_now=True)
    confirmed_at = models.DateTimeField("Confirmado em", null=True, blank=True)
    delivered_at = models.DateTimeField("Entregue em", null=True, blank=True)
    canceled_at = models.DateTimeField("Cancelado em", null=True, blank=True)
    last_status_changed_at = models.DateTimeField("Última Mudança de Status", auto_now_add=True)

    # ------------------------------
    # RESPONSABILIDADES
    # ------------------------------

    responsible = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="responsible_orders",
        verbose_name="Responsável"              # Atendente ou vendedor
    )
    confirmed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="orders_confirmed",
        verbose_name="Confirmado por"
    )
    canceled_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="orders_canceled",
        verbose_name="Cancelado por"
    )

    # ------------------------------
    # STATUS E COMENTÁRIOS
    # ------------------------------

    status = models.CharField(
        "Status Atual",
        max_length=30,
        choices=OrderStatus.choices,
        default=OrderStatus.NEW
    )


    internal_notes = models.TextField("Notas Internas", blank=True)            # Apenas para equipe
    observations = models.TextField("Observações do Cliente", blank=True)      # Visível ao cliente

    # ------------------------------
    # METADADOS DO MODELO
    # ------------------------------

    class Meta:
        verbose_name = "Pedido"
        verbose_name_plural = "Pedidos"
        ordering = ["-created_at"]

    def __str__(self):
        status = "Cancelado" if self.is_canceled else self.get_order_type_display()
        return f"{status.upper()} - {self.customer.name} ({self.scheduled_date or 'Sem data'})"


    # ------------------------------
    # REGRAS DE NEGÓCIO / PROPRIEDADES
    # ------------------------------

    def save(self, *args, **kwargs):
        is_update = self.pk is not None

        if is_update:
            previous = Order.objects.get(pk=self.pk)
            if previous.status != self.status:
                self.last_status_changed_at = timezone.now()

                # Import inline para evitar import circular
                from .order_status_history import OrderStatusHistory

                # Captura o usuário atual, se possível
                user = get_current_user() or self.responsible

                OrderStatusHistory.objects.create(
                    order=self,
                    previous_status=previous.status,
                    new_status=self.status,
                    changed_by=user,
                )

        # Recalcula os totais com base nos itens
        self.total_gross = sum(item.total_price for item in self.items.all())
        self.total_net = self.total_gross - self.discount

        # Calcula os totais ao salvar
        self.total_gross = sum(item.total_price for item in self.items.all())
        self.total_net = self.total_gross - self.discount
        super().save(*args, **kwargs)
    


    @property
    def is_confirmed(self):
        return self.confirmed_at is not None

    @property
    def is_delivered(self):
        return self.delivered_at is not None

    @property
    def is_canceled(self):
        return self.canceled_at is not None

    @property
    def full_delivery_address(self):
        # Se não tiver endereço específico, usa o padrão do cliente
        return self.delivery_address or (self.customer.default_address if self.customer else "")

    @property
    def total_items(self):
        return self.items.count()

    @property
    def is_paid(self):
        return self.paid_value >= self.total_net

    @property
    def status_label(self):
        return self.status.name if self.status else "Indefinido"

    @property
    def has_internal_notes(self):
        return bool(self.internal_notes)

    @property
    def delivery_day_display(self):
        if not self.scheduled_date:
            return "Data indefinida"
        return self.scheduled_date.strftime("%A, %d/%m").capitalize()

    @property
    def delay_days(self):
        if self.scheduled_date and not self.delivered_at:
            return (timezone.now().date() - self.scheduled_date).days
        return 0

    @property
    def expected_revenue(self):
        return self.total_net if not self.is_canceled else Decimal("0.00")
    
    @property
    def is_final_status(self):
        return self.status in [
            self.OrderStatus.DELIVERED,
            self.OrderStatus.CANCELED,
        ]

    @property
    def status_display(self):
        return self.get_status_display()

