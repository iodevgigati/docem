import uuid
from django.db import models
from django.utils import timezone


class Customer(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Dados de identificação
    name = models.CharField("Nome", max_length=100)
    email = models.EmailField("Email", blank=True)
    phone = models.CharField("Telefone / WhatsApp", max_length=20, blank=True)
    cpf = models.CharField("CPF", max_length=14, blank=True)

    # Perfil
    address = models.TextField("Endereço", blank=True)
    birth_date = models.DateField("Data de Nascimento", null=True, blank=True)
    marketing_opt_in = models.BooleanField("Aceita receber promoções?", default=True)
    notes = models.TextField("Notas internas", blank=True)

    # Campos estratégicos
    customer_type = models.CharField(
        "Tipo de Cliente",
        max_length=20,
        choices=[
            ("individual", "Pessoa Física"),
            ("corporate", "Empresa / Pessoa Jurídica"),
            ("reseller", "Revendedor(a)"),
            ("event", "Organizador de Evento"),
        ],
        default="individual"
    )
    referral_source = models.CharField(
        "Como nos conheceu?",
        max_length=50,
        blank=True,
        help_text="Ex: Instagram, Indicação, Google, Cartão, Outdoor"
    )
    preferred_contact_channel = models.CharField(
        "Canal preferido de contato",
        max_length=20,
        choices=[
            ("whatsapp", "WhatsApp"),
            ("email", "Email"),
            ("sms", "SMS"),
            ("phone", "Ligação"),
        ],
        default="whatsapp"
    )
    is_vip = models.BooleanField("Cliente VIP", default=False)
    loyalty_points = models.PositiveIntegerField("Pontos de Fidelidade", default=0)
    last_contact_date = models.DateField("Último contato", null=True, blank=True)
    preferred_products = models.TextField("Preferências / Produtos favoritos", blank=True)

    # Status e controle
    is_active = models.BooleanField("Ativo", default=True)
    created_at = models.DateTimeField("Criado em", auto_now_add=True)
    updated_at = models.DateTimeField("Atualizado em", auto_now=True)

    class Meta:
        verbose_name = "Cliente"
        verbose_name_plural = "Clientes"
        ordering = ["name"]

    def __str__(self):
        return self.name

    # -----------------------
    # Funções auxiliares UX
    # -----------------------

    @property
    def first_name(self):
        return self.name.split(" ")[0] if self.name else ""

    @property
    def age(self):
        if not self.birth_date:
            return None
        today = timezone.now().date()
        return today.year - self.birth_date.year - (
            (today.month, today.day) < (self.birth_date.month, self.birth_date.day)
        )

    @property
    def is_birthday_today(self):
        if not self.birth_date:
            return False
        today = timezone.now().date()
        return self.birth_date.day == today.day and self.birth_date.month == today.month

    @property
    def next_birthday(self):
        if not self.birth_date:
            return None
        today = timezone.now().date()
        this_year = today.replace(month=self.birth_date.month, day=self.birth_date.day)
        return this_year if this_year >= today else this_year.replace(year=today.year + 1)

    @property
    def days_until_birthday(self):
        next_bday = self.next_birthday
        return (next_bday - timezone.now().date()).days if next_bday else None

    @property
    def whatsapp_link(self):
        if self.phone:
            number = ''.join(filter(str.isdigit, self.phone))
            return f"https://wa.me/55{number}"
        return ""

    @property
    def formatted_phone(self):
        digits = ''.join(filter(str.isdigit, self.phone))
        if len(digits) == 11:
            return f"({digits[:2]}) {digits[2:7]}-{digits[7:]}"
        return self.phone

    @property
    def has_contact(self):
        return bool(self.phone or self.email)

    @property
    def has_family_members(self):
        return self.people.exists()

    @property
    def last_order_date(self):
        if hasattr(self, "orders") and self.orders.exists():
            return self.orders.order_by("-created_at").first().created_at
        return None


class Person(models.Model):
    """
    Pessoa homenageada ou vinculada ao cliente (ex: filho, neto, sobrinha).
    """
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    customer = models.ForeignKey(Customer, on_delete=models.CASCADE, related_name="people")
    name = models.CharField("Nome", max_length=100)
    birth_date = models.DateField("Data de Nascimento", null=True, blank=True)
    relation = models.CharField("Relação com o cliente", max_length=50, help_text="Ex: filho, neto, sobrinha", blank=True)

    class Meta:
        verbose_name = "Pessoa (Homenageado)"
        verbose_name_plural = "Pessoas (Homenageados)"
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.relation})"

    # -----------------------
    # Funções auxiliares UX
    # -----------------------

    @property
    def age(self):
        if not self.birth_date:
            return None
        today = timezone.now().date()
        return today.year - self.birth_date.year - (
            (today.month, today.day) < (self.birth_date.month, self.birth_date.day)
        )

    @property
    def is_birthday_today(self):
        if not self.birth_date:
            return False
        today = timezone.now().date()
        return self.birth_date.day == today.day and self.birth_date.month == today.month

    @property
    def next_birthday(self):
        if not self.birth_date:
            return None
        today = timezone.now().date()
        this_year = today.replace(month=self.birth_date.month, day=self.birth_date.day)
        return this_year if this_year >= today else this_year.replace(year=today.year + 1)

    @property
    def days_until_birthday(self):
        next_bday = self.next_birthday
        return (next_bday - timezone.now().date()).days if next_bday else None

    @property
    def age_range(self):
        if not self.age:
            return "N/D"
        if self.age < 5:
            return "Bebê"
        elif self.age < 12:
            return "Infantil"
        elif self.age < 18:
            return "Adolescente"
        elif self.age < 60:
            return "Adulto"
        else:
            return "Idoso"

    @property
    def formatted_relation(self):
        return self.relation.capitalize() if self.relation else "N/D"
