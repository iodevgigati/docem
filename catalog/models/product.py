# catalog/models/product.py
import uuid
from django.db import models
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from django.urls import reverse
from django.core.exceptions import ValidationError

# ------------------------------
# Enum: Prioridade de Catálogo
# ------------------------------
class CatalogPriority(models.IntegerChoices):
    HIGH = 10, _("Alta prioridade")
    MEDIUM = 100, _("Prioridade média")
    LOW = 999, _("Baixa prioridade")


# ------------------------------
# Produto do Catálogo
# ------------------------------
class CatalogProduct(models.Model):

    class ProductType(models.TextChoices):
        CAKE = "cake", _("Bolo")
        SWEET = "sweet", _("Doce")
        SAVORY = "savory", _("Salgado")
        COMBO = "combo", _("Combo")
        OTHER = "other", _("Outro")

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_("Nome"), max_length=100)
    slug = models.SlugField(_("Slug"), unique=True)
    description = models.TextField(_("Descrição"), blank=True)

    type = models.CharField(
        _("Tipo"),
        max_length=20,
        choices=ProductType.choices
    )

    cake = models.ForeignKey(
        "cakes.Cake",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="catalog_entries",
        verbose_name=_("Bolo relacionado")
    )

    is_active = models.BooleanField(_("Ativo para vendas?"), default=True)
    is_featured = models.BooleanField(_("Destacar no catálogo?"), default=False)

    order_priority = models.PositiveSmallIntegerField(
        _("Prioridade de exibição"),
        choices=CatalogPriority.choices,
        default=CatalogPriority.MEDIUM,
        help_text=_("Determina a ordem em que o produto aparece no catálogo. Quanto menor, mais prioridade.")
    )

    sort_order = models.PositiveIntegerField(
        _("Ordem"),
        default=0,
        db_index=True
    )

    category = models.ForeignKey(
        "catalog.CatalogCategory",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="products",
        verbose_name="Categoria"
    )


    cover_image = models.ImageField(
        _("Imagem de Capa"),
        upload_to="catalog/covers/",
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(_("Criado em"), auto_now_add=True)
    updated_at = models.DateTimeField(_("Atualizado em"), auto_now=True)

    class Meta:
        verbose_name = _("Produto de Catálogo")
        verbose_name_plural = _("Produtos de Catálogo")
        ordering = ["order_priority", "name"]


    def clean(self):
        super().clean()
        print(f"VALIDANDO: order_priority = {self.order_priority}")  # DEBUG
        if self.order_priority not in CatalogPriority.values:
            raise ValidationError({
                "order_priority": _(
                    f"A prioridade '{self.order_priority}' não é permitida. "
                    f"Use uma das seguintes: {', '.join(str(v) for v in CatalogPriority.values)}."
                )
            })


    def save(self, *args, **kwargs):
        self.full_clean()  # força a validação antes de salvar
        super().save(*args, **kwargs)


    def __str__(self):
        return self.name

    # ----------------------
    # Propriedades Auxiliares
    # ----------------------

    @property
    def product_reference(self):
        """Retorna a referência ao objeto de origem (ex: Cake)."""
        if self.type == self.ProductType.CAKE and self.cake:
            return self.cake
        return None

    @property
    def is_combo(self):
        return self.type == self.ProductType.COMBO

    @property
    def has_image(self):
        return bool(self.cover_image)


    # ----------------------
    # Exibição no Admin
    # ----------------------

    def cover_image_thumb(self):
        if self.cover_image:
            return format_html(
                '<img src="{}" width="80" style="border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.2);" />',
                self.cover_image.url
            )
        return "-"
    cover_image_thumb.short_description = _("Imagem")

    def type_badge(self):
        color = {
            "cake": "#6f42c1",
            "sweet": "#d63384",
            "savory": "#fd7e14",
            "combo": "#198754",
            "other": "#6c757d"
        }.get(self.type, "#adb5bd")

        return format_html(
            '<span class="badge" style="background-color:{}">{}</span>',
            color, self.get_type_display()
        )
    type_badge.short_description = _("Tipo")

    def status_badge(self):
        if self.is_active:
            return format_html('<span class="badge bg-success">Ativo</span>')
        return format_html('<span class="badge bg-secondary">Inativo</span>')
    status_badge.short_description = _("Status")

    @classmethod
    def from_cake(cls, cake):
        """
        Cria um CatalogProduct a partir de um Cake, incluindo imagem de catálogo.
        """
        if not isinstance(cake, Cake):
            raise TypeError("Esperado um objeto do tipo Cake.")
        
        if not cake.has_catalog_image:
            raise ValueError(f"O bolo '{cake.name}' não possui imagem de catálogo.")

        image_obj = cake.get_catalog_image
        image_file = image_obj.image
        image_name = os.path.basename(image_file.name)

        instance = cls(
            name=cake.name,
            slug=cake.slug,
            description=cake.description,
            type=cls.ProductType.CAKE,
            cake=cake,
            is_active=cake.is_active,
            is_featured=False,
            order_priority=CatalogPriority.MEDIUM,
        )

        if image_file:
            instance.cover_image.save(image_name, ContentFile(image_file.read()), save=False)

        instance.full_clean()
        instance.save()
        return instance
