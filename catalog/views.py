from django.shortcuts import get_object_or_404, render
from django.db.models import Count, Q, Prefetch
from .models import CatalogProduct, CatalogCategory
from showcase.models import SiteConfiguration, ShowcaseSection

def catalog_shop(request):
    search_query = request.GET.get("q", "").strip()
    type_filter = request.GET.get("type", "").strip()
    order = request.GET.get("order", "").strip()

    # Categorias ativas com contagem de produtos
    categories = (
        CatalogCategory.objects.filter(is_active=True)
        .annotate(
            product_count=Count(
                "products",
                filter=Q(products__is_active=True)
            )
        )
        .order_by("order_priority", "name")
    )

    # Produtos ativos
    products = (
        CatalogProduct.objects
        .filter(is_active=True)
        .select_related("category", "cake")
        .prefetch_related("items__item")
    )

    if search_query:
        products = products.filter(name__icontains=search_query)
    if type_filter:
        products = products.filter(type=type_filter)

    if order == "name":
        products = products.order_by("name")
    else:
        products = products.order_by("order_priority", "sort_order", "name")

    # 🔹 Tratamento da imagem e preço dinâmico
    for p in products:
        # 1️⃣ Cover image
        if p.cover_image:
            image_url = p.cover_image.url
        elif p.product_reference:
            img = p.product_reference.images.filter(image_type="catalogo").first()
            image_url = img.image.url if img else None
        else:
            image_url = "/static/assets/images/no-image.png"
        setattr(p, "display_image", image_url)

        # 2️⃣ Preço dinâmico
        if p.type == "combo":
            total_price = sum([i.total_estimated_price for i in p.items.all()])
            price = total_price if total_price > 0 else None
        else:
            price = getattr(p, "estimated_price", None)

        if price and price > 0:
            display_price = f"R$ {price:,.2f}"
        else:
            display_price = "Preço sob consulta"

        setattr(p, "display_price", display_price)
        setattr(p, "display_old_price", None)

    # Produtos em destaque
    featured_products = (
        CatalogProduct.objects.filter(is_active=True, is_featured=True)
        .select_related("category")
        .prefetch_related("items__item")
        .order_by("order_priority")[:3]
    )

    for p in featured_products:
        if p.cover_image:
            image_url = p.cover_image.url
        elif p.product_reference:
            img = p.product_reference.images.filter(image_type="catalogo").first()
            image_url = img.image.url if img else None
        else:
            image_url = "/static/assets/images/no-image.png"
        setattr(p, "display_image", image_url)

        if p.type == "combo":
            total_price = sum([i.total_estimated_price for i in p.items.all()])
            price = total_price if total_price > 0 else None
        else:
            price = getattr(p, "estimated_price", None)

        display_price = f"R$ {price:,.2f}" if price and price > 0 else "Preço sob consulta"

        setattr(p, "display_price", display_price)
        setattr(p, "display_old_price", None)

    showcase_sections = ShowcaseSection.objects.filter(is_active=True).prefetch_related(
        Prefetch("items__product")
    )

    context = {
        "config": SiteConfiguration.objects.first(),
        "categories": list(categories),
        "products": products,
        "featured_products": featured_products,
        "showcase_sections": showcase_sections,
        "search_query": search_query,
        "type_filter": type_filter,
        "order": order,
        "page_title": "Catálogo de Produtos",
        "breadcrumbs": [
            {"name": "Home", "url": "/"},
            {"name": "Catálogo", "url": "#"},
        ],
    }
    return render(request, "pages/shop.html", context)



def catalog_category_list(request):
    categories = CatalogCategory.objects.filter(is_active=True).order_by("order_priority", "name")
    context = {
        "categories": categories,
        "page_title": "Categorias | Catálogo",
        "breadcrumbs": [
            {"name": "Home", "url": "/"},
            {"name": "Categorias", "url": "#"},
        ],
    }
    return render(request, "catalog/category_list.html", context)


def catalog_category_detail(request, slug):
    category = get_object_or_404(CatalogCategory, slug=slug, is_active=True)
    products = CatalogProduct.objects.filter(category=category, is_active=True).select_related("category").order_by("order_priority", "sort_order")
    # fallback price
    for p in products:
        setattr(p, "display_price", "R$ 59,90")
        setattr(p, "display_old_price", None)

    context = {
        "category": category,
        "products": products,
        "page_title": f"{category.name} | Catálogo",
        "breadcrumbs": [
            {"name": "Home", "url": "/"},
            {"name": "Catálogo", "url": "/catalog/"},
            {"name": category.name, "url": "#"},
        ],
    }
    return render(request, "catalog/category_detail.html", context)


def catalog_product_detail(request, slug):
    product = get_object_or_404(CatalogProduct, slug=slug, is_active=True)
    # related products simples
    related_products = (
        CatalogProduct.objects.filter(type=product.type, is_active=True)
        .exclude(id=product.id)
        .order_by("order_priority")[:4]
    )
    # fallback price
    setattr(product, "display_price", "R$ 59,90")
    setattr(product, "display_old_price", None)

    context = {
        "product": product,
        "related_products": related_products,
        "page_title": f"{product.name} | Catálogo",
        "breadcrumbs": [
            {"name": "Home", "url": "/"},
            {"name": "Catálogo", "url": "/catalog/"},
            {"name": product.name, "url": "#"},
        ],
    }
    return render(request, "catalog/product_detail.html", context)
