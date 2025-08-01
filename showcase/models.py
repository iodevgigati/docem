# showcase/models.py
from django.db import models
from django.utils.html import format_html
from catalog.models import CatalogProduct


# ------------------------------------------------------------------------------
# CONFIGURAÇÃO DO SITE
# ------------------------------------------------------------------------------
class SiteConfiguration(models.Model):
    # Informações institucionais
    site_name = models.CharField("Nome do site", max_length=100, default="Doceria X")
    homepage_title = models.CharField("Título da homepage", max_length=200, blank=True)
    homepage_subtitle = models.TextField("Subtítulo da homepage", blank=True)

    # Contato
    contact_email = models.EmailField("Email de contato", blank=True)
    whatsapp_number = models.CharField("WhatsApp", max_length=20, blank=True)
    instagram_url = models.URLField("Instagram", blank=True)
    facebook_url = models.URLField("Facebook", blank=True)

    # Links estratégicos
    show_catalog_link = models.BooleanField("Exibir link para catálogo?", default=True)
    show_testimonials = models.BooleanField("Exibir depoimentos?", default=True)
    show_featured_products = models.BooleanField("Exibir produtos em destaque?", default=True)

    # Elementos visuais
    logo = models.ImageField("Logo", upload_to="site/", blank=True, null=True)
    favicon = models.ImageField("Favicon", upload_to="site/", blank=True, null=True)
    primary_color = models.CharField("Cor primária (hex)", max_length=7, default="#f06292")

    # Metadados
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Configuração do Site"
        verbose_name_plural = "Configurações do Site"

    def __str__(self):
        return "Configurações do Site"

    @property
    def whatsapp_link(self):
        if not self.whatsapp_number:
            return ""
        return f"https://wa.me/{self.whatsapp_number.replace('+', '').replace(' ', '').replace('-', '')}"

    def logo_preview(self):
        if self.logo:
            return format_html('<img src="{}" height="50" style="border-radius:6px" />', self.logo.url)
        return "(Sem logo)"
    logo_preview.short_description = "Preview da Logo"


# ------------------------------------------------------------------------------
# SEÇÃO DA VITRINE
# ------------------------------------------------------------------------------
class ShowcaseSection(models.Model):
    title = models.CharField("Título da seção", max_length=100)
    subtitle = models.CharField("Subtítulo", max_length=200, blank=True)
    slug = models.SlugField("Slug", unique=True)
    is_active = models.BooleanField("Ativa?", default=True)
    order = models.PositiveIntegerField("Ordem de exibição", default=0)

    class Meta:
        ordering = ["order"]
        verbose_name = "Seção da Vitrine"
        verbose_name_plural = "Seções da Vitrine"

    def __str__(self):
        return self.title

    @property
    def item_count(self):
        return self.items.count()


# ------------------------------------------------------------------------------
# ITEM DENTRO DE UMA SEÇÃO
# ------------------------------------------------------------------------------
class ShowcaseItem(models.Model):
    section = models.ForeignKey(ShowcaseSection, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(CatalogProduct, on_delete=models.CASCADE)
    highlight_text = models.CharField("Texto de destaque", max_length=100, blank=True)
    custom_price = models.DecimalField("Preço personalizado", max_digits=8, decimal_places=2, null=True, blank=True)
    order = models.PositiveIntegerField("Ordem", default=0)

    class Meta:
        ordering = ["order"]
        verbose_name = "Item da Vitrine"
        verbose_name_plural = "Itens da Vitrine"

    def __str__(self):
        return f"{self.product.name} em {self.section.title}"

    @property
    def display_price(self):
        return self.custom_price or self.product.estimated_price

    def product_thumbnail(self):
        if self.product.cover_image:
            return format_html('<img src="{}" height="40" style="border-radius:4px"/>', self.product.cover_image.url)
        return "(sem imagem)"
    product_thumbnail.short_description = "Imagem"
