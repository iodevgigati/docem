from django.urls import path
from . import views

app_name = "catalog"

urlpatterns = [
    path("", views.catalog_shop, name="catalog_shop"),
    path("categorias/", views.catalog_category_list, name="catalog_category_list"),
    path("categorias/<slug:slug>/", views.catalog_category_detail, name="catalog_category_detail"),
    path("<slug:slug>/", views.catalog_product_detail, name="product_detail"),
]
