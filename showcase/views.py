from django.shortcuts import render
from django.urls import reverse
from .models import SiteConfiguration, ShowcaseSection, ShowcaseItem


def index(request):
    """Página inicial com seções dinâmicas e banner principal."""
    config = SiteConfiguration.objects.first()
    sections = (
        ShowcaseSection.objects
        .prefetch_related("items__product")
        .filter(is_active=True)
    )

    # Obtém banner principal ou usa valores padrão
    banner_item = ShowcaseItem.objects.filter(section__slug="banner-principal").first()
    banner = {
        "subtitle": getattr(banner_item, "subtitle", "Bem-vindo à"),
        "title": getattr(banner_item, "title", "Doceria <span>Encantada</span>"),
        "text": getattr(banner_item, "description", "Sabores únicos para momentos especiais."),
        "button_text": getattr(banner_item, "button_text", "Ver Catálogo"),
        # 🔹 Agora usando reverse para a rota correta do catálogo
        "button_url": getattr(
            banner_item,
            "button_url",
            reverse("catalog:catalog_shop")
        ),
        "image_url": banner_item.image.url if banner_item and banner_item.image else "/static/assets/images/banner-image.png",
    }

    return render(request, "pages/index.html", {
        "config": config,
        "sections": sections,
        "banner": banner,
    })


def about(request):
    """Página institucional Sobre."""
    config = SiteConfiguration.objects.first()
    return render(request, "pages/about.html", {"config": config})


def contact(request):
    """Página institucional Contato."""
    config = SiteConfiguration.objects.first()
    return render(request, "pages/contact.html", {"config": config})
