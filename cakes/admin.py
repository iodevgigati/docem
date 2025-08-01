#cakes/admin.py
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from .models import (
    Cake, CakeSize, CakeImage, CakeComposition,
    CakeFlavor, CakeIngredient, CakeAllergen,
    NutritionalInfo
)
from django.utils.safestring import mark_safe
from commons.enums import ImageType, get_image_type_description 
from catalog.models import CatalogProduct
from django.contrib.admin import SimpleListFilter
from django.db.models import Exists, OuterRef
from django.utils.text import slugify
from django.http import HttpResponseRedirect
from crum import get_current_user








FALLBACK_IMAGE_URL = "/static/img/no-image.png"  # Ajuste esse caminho conforme seu projeto

# No topo do admin.py ou em utils
def safe_float(val, default=0.0):
    try:
        return float(val)
    except (TypeError, ValueError):
        return default



# ---------- Subinlines da Composição (usados em CakeCompositionAdmin) ---------- #

class CakeFlavorInline(admin.TabularInline):
    model = CakeFlavor
    extra = 1
    min_num = 1
    verbose_name = "Sabor"
    verbose_name_plural = "Sabores"

class CakeIngredientInline(admin.TabularInline):
    model = CakeIngredient
    extra = 1
    verbose_name = "Ingrediente"
    verbose_name_plural = "Ingredientes"

class CakeAllergenInline(admin.TabularInline):
    model = CakeAllergen
    extra = 1
    verbose_name = "Alergênico"
    verbose_name_plural = "Alergênicos"

class CakeTagInline(admin.TabularInline):
    model = Cake.tags.rel.related_model  # ou diretamente CakeTag
    extra = 1
    verbose_name = "Tag"
    verbose_name_plural = "Tags"

# ---------- Inlines principais usados no Cake ---------- #

class CakeCompositionInline(admin.StackedInline):
    model = CakeComposition
    extra = 0
    max_num = 1
    show_change_link = True
    fieldsets = (
        (None, {
            "fields": (),  # ← Sem campos diretos
            "description": "Composição principal — edite sabores e ingredientes no botão abaixo"
        }),
    )

class CakeSizeInline(admin.TabularInline):
    model = CakeSize
    extra = 1
    min_num = 1
    show_change_link = False

class CakeImageInline(admin.TabularInline):
    model = CakeImage
    extra = 1
    show_change_link = False
    can_delete = True 
    fields = ("preview", "image", "image_type", "is_cover", "display_tags")
    readonly_fields = ("preview", "display_tags")

    def formfield_for_dbfield(self, db_field, **kwargs):
        formfield = super().formfield_for_dbfield(db_field, **kwargs)
        if db_field.name == "image_type":
            formfield.help_text = "Use 'Catálogo' para imagem de vitrine pública, 'Detalhe' para textura e acabamento."
        return formfield

    @admin.display(description="Visualização")
    def preview(self, obj):
        if obj.image:
            return format_html(
                '''
                <div style="display:flex; align-items:center; gap:8px;">
                    <a href="{url}" target="_blank">
                        <img src="{url}" style="height:64px; border-radius:6px; border:1px solid #ccc;" />
                    </a>
                    <a class="button" href="{url}" target="_blank" style="
                        padding: 4px 8px;
                        background-color: #007bff;
                        color: white;
                        font-size: 12px;
                        border-radius: 4px;
                        text-decoration: none;
                    ">Ver</a>
                </div>
                ''',
                url=obj.image.url
            )
        return format_html('<span style="opacity: 0.5;">Sem imagem</span>')

    @admin.display(description="Tags")
    def display_tags(self, obj):
        tags = []

        if obj.is_cover:
            tags.append('<span class="badge bg-primary text-white">Capa</span>')

        if obj.image_type:
            color_map = {
                ImageType.CATALOGO: "bg-success",
                ImageType.PRINCIPAL: "bg-info",
                ImageType.GALERIA: "bg-secondary",
                ImageType.DETALHE: "bg-warning text-dark"
            }
            color_class = color_map.get(obj.image_type, "bg-light text-dark")
            label = obj.get_image_type_display()
            help_text = get_image_type_description(obj.image_type)

            tags.append(
                f'<span class="badge {color_class}" title="{help_text}">{label}</span>'
            )

        return mark_safe(" ".join(tags)) if tags else format_html('<span style="opacity:0.5;">Sem tags</span>')




class NutritionalInfoInline(admin.StackedInline):
    model = NutritionalInfo
    extra = 0
    max_num = 1
    show_change_link = False
    fieldsets = (
        ("Informações nutricionais por porção", {
            "fields": (
                "portion_description",
                ("energy_kcal", "energy_kj"),
                ("carbohydrates_g", "vd_carbohydrates"),
                ("proteins_g", "vd_proteins"),
                ("total_fats_g", "vd_total_fats"),
                ("saturated_fats_g", "vd_saturated_fats"),
                ("trans_fats_g",), 
                ("fiber_g", "vd_fiber"),
                ("sodium_mg", "vd_sodium"),
            ),
            "description": "Valores diários baseados em uma dieta de 2.000 kcal."
        }),
    )



# ---------- Botão: editar composição detalhada ---------- #

def edit_composition_link(self, obj):
    if hasattr(obj, 'composition'):
        url = reverse("admin:cakes_cakecomposition_change", args=[obj.composition.id])
        return format_html(f"<a class='button' href='{url}'>Editar composição completa</a>")
    return "—"
edit_composition_link.short_description = "Composição detalhada"

# ---------- Admin principal do Cake ---------- #

# -------------------------
# ACTIONS
# -------------------------
@admin.action(description="📦 Incluir no catálogo")
def incluir_no_catalogo(modeladmin, request, queryset):
    from catalog.models import CatalogProduct
    from django.template.defaultfilters import slugify

    count = 0
    for cake in queryset:
        if cake.catalog_product is None:
            image = cake.get_catalog_image
            CatalogProduct.objects.create(
                cake=cake,
                name=cake.name,
                slug=slugify(cake.name),
                type="cake",
                is_active=True,
                order_priority=10,
                cover_image=image.image if image else None,
            )
            count += 1

    modeladmin.message_user(request, f"{count} bolo(s) incluído(s) no catálogo com sucesso.")



@admin.action(description="🧹 Remover do catálogo")
def remover_do_catalogo(modeladmin, request, queryset):
    """
    Remove o CatalogProduct associado aos bolos selecionados.
    Atualiza a instância para refletir corretamente no Django Admin.
    """
    removidos = 0
    erros = []

    for cake in queryset:
        try:
            if cake.catalog_product:
                cake.catalog_product.delete()
                removidos += 1
        except Exception as e:
            erros.append(f"{cake.name}: {str(e)}")

    # Mensagem de sucesso
    if removidos > 0:
        modeladmin.message_user(
            request,
            f"{removidos} bolo(s) removido(s) do catálogo com sucesso.",
            level="SUCCESS"
        )

    # Mensagem de erro
    if erros:
        modeladmin.message_user(
            request,
            f"Alguns bolos não puderam ser removidos:\n" + "\n".join(erros),
            level="ERROR"
        )

    # 🔁 Força atualização da tabela no Django Admin
    return HttpResponseRedirect(request.get_full_path())



@admin.action(description="🔁 Atualizar imagem do catálogo")
def atualizar_imagem_catalogo(modeladmin, request, queryset):
    count = 0
    for cake in queryset:
        if hasattr(cake, "catalog_product") and cake.cover_image:
            cake.catalog_product.cover_image = cake.cover_image
            cake.catalog_product.save()
            count += 1
    modeladmin.message_user(request, f"Imagem atualizada em {count} produtos do catálogo.")


# -------------------------
# FILTERS
# -------------------------

class CatalogoStatusFilter(SimpleListFilter):
    title = "No catálogo"
    parameter_name = "tem_catalogo"

    def lookups(self, request, model_admin):
        return [("sim", "Sim"), ("nao", "Não")]

    def queryset(self, request, queryset):
        if self.value() == "sim":
            return queryset.filter(catalog_product__isnull=False)
        if self.value() == "nao":
            return queryset.filter(catalog_product__isnull=True)
        return queryset


@admin.register(Cake)
class CakeAdmin(admin.ModelAdmin):
    class Media:
        css = {
            "all": ("css/admin_custom.css",)
    }
    list_display = (
        "thumbnail", "name", "category", "occasion", "cake_type",
        "customizable", "is_active", "is_available_for_delivery", "is_available_for_pickup",
        "production_time_days", "badge_catalogo", "highlighted_claims_display", 
        "label_comercial_display", "tags_display", "decoration_summary",
        "catalog_entry_link", "public_link",
    )
    list_filter = ("category", "customizable", "is_active")
    search_fields = ("name", "description", "internal_notes", CatalogoStatusFilter)
    ordering = ("-created_at",)
    readonly_fields = (
        "created_at", "updated_at",
        "edit_composition_link",
        "preview_image", "preview_gallery"  # precisa existir como métodos
    )
    actions = [incluir_no_catalogo, remover_do_catalogo]
    fieldsets = (
        ("Informações principais", {
            "fields": (
                "preview_gallery",
                "name", "description", "category", "cake_type", "occasion"
            )
        }),
        ("Decoração temática", {
            "fields": ("theme", "highlight_age", "has_topper", "has_candles", "decoration_notes")
        }),
        ("Configurações", {
            "fields": ("customizable", "estimated_weight_kg", "production_time_days")
        }),
        ("Disponibilidade", {
            "fields": ("is_available_for_delivery", "is_available_for_pickup", "is_active")
        }),
        ("Notas internas", {
            "fields": ("internal_notes",)
        }),
        ("Timestamps", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",)
        }),
    )


    inlines = [
        CakeCompositionInline,
        CakeSizeInline,
        CakeTagInline, 
        CakeImageInline,
        NutritionalInfoInline
    ]

    def save_model(self, request, obj, form, change):
        user = get_current_user()
        if user and not user.is_anonymous:
            if not obj.pk:
                obj.created_by = user
            obj.last_modified_by = user
        super().save_model(request, obj, form, change)


    @admin.display(description="Decoração")
    def decoration_summary(self, obj):
        parts = []
        if obj.theme:
            parts.append(f"🎨 Tema: {obj.theme}")
        if obj.highlight_age:
            parts.append(f"🎂 Idade: {obj.highlight_age}")
        if obj.has_topper:
            parts.append("🧁 Topper")
        if obj.has_candles:
            parts.append("🕯️ Vela")
        return mark_safe("<br>".join(parts)) if parts else "—"
    
    @admin.display(description="Alegações", ordering="id")
    def highlighted_claims_display(self, obj):
        return ", ".join(obj.highlighted_claims) if obj.highlighted_claims else "—"

    @admin.display(description="Comercial")
    def label_comercial_display(self, obj):
        return obj.label_comercial or "—"

    @admin.display(description="Tags")
    def tags_display(self, obj):
        tags = obj.tag_list
        if not tags:
            return format_html('<span style="opacity: 0.5;">—</span>')

        max_visible = 3
        html = '<div style="display: flex; flex-wrap: wrap; gap: 4px;">'

        for tag in tags[:max_visible]:
            html += format_html(
                '<span style="'
                'background-color: #17a2b8; '
                'color: white; '
                'padding: 3px 8px; '
                'border-radius: 16px; '
                'font-size: 12px; '
                'white-space: nowrap;'
                'box-shadow: 0 1px 2px rgba(0,0,0,0.1);'
                '">{}</span>',
                tag
            )

        if len(tags) > max_visible:
            html += format_html(
                '<span style="'
                'background-color: #6c757d; '
                'color: white; '
                'padding: 3px 8px; '
                'border-radius: 16px; '
                'font-size: 12px; '
                'white-space: nowrap;'
                'box-shadow: 0 1px 2px rgba(0,0,0,0.1);'
                '">+{} mais</span>',
                len(tags) - max_visible
            )

        html += '</div>'
        return mark_safe(html)




    @admin.display(description="Link Público")
    def public_link(self, obj):
        entry = obj.catalog_entries.first()
        if not entry:
            return "-"
        if not hasattr(entry, "catalog_url"):
            return "(sem url)"
        return format_html(
            '<a href="{}" target="_blank" title="Ver produto público"><i class="fas fa-external-link-alt"></i></a>',
            entry.catalog_url
        )
    

    def get_cover_image(self, obj):
        return obj.images.filter(is_cover=True).first() or obj.images.first()
    
    def preview_image(self, obj):
        image = self.get_cover_image(obj)
        if image:
            return format_html(
                '''
                <a href="{url}" target="_blank">
                    <img src="{url}" width="400" style="border-radius: 8px; transition: 0.3s;" onmouseover="this.style.transform='scale(1.05)'" onmouseout="this.style.transform='scale(1)'" />
                </a>
                ''',
                url=image.url
            )
        return format_html('<img src="{}" width="300" style="opacity: 0.5;" />', FALLBACK_IMAGE_URL)
    preview_image.short_description = "Imagem principal"

    def preview_gallery(self, obj):
        if not obj.id:
            return format_html('<p style="opacity: 0.5;">Salve o bolo antes de visualizar a galeria.</p>')

        images = list(obj.images.all())
        if not images:
            return format_html('<p style="opacity: 0.5;">Sem imagens cadastradas.</p>')

        html = f'''
        <style>
            .carousel-container {{
                position: relative;
                width: 400px;
                overflow: hidden;
                border-radius: 8px;
                border: 1px solid #ddd;
            }}
            .carousel-track {{
                display: flex;
                transition: transform 0.3s ease;
                min-width: 400px;
            }}
            .carousel-slide {{
                min-width: 400px;
                box-sizing: border-box;
                padding: 4px;
            }}
            .carousel-slide img {{
                width: 100%;
                border-radius: 8px;
                border: 3px solid transparent;
            }}
            .carousel-slide.cover img {{
                border-color: #4caf50;
            }}
            .carousel-arrow {{
                position: absolute;
                top: 50%;
                transform: translateY(-50%);
                font-size: 28px;
                background: rgba(255, 255, 255, 0.7);
                border: none;
                cursor: pointer;
                z-index: 10;
            }}
            .carousel-arrow.left {{ left: 5px; }}
            .carousel-arrow.right {{ right: 5px; }}
        </style>

        <div class="carousel-container">
            <div class="carousel-track" id="carousel-track-{obj.id}">
        '''

        for img in images:
            css_class = "carousel-slide cover" if img.is_cover else "carousel-slide"
            html += f'''
                <div class="{css_class}">
                    <img src="{img.image.url}" title="{img.image_type}" />
                </div>
            '''

        html += '</div>'

        if len(images) > 1:
            html += f'''
                <button class="carousel-arrow left" onclick="moveSlide('{obj.id}', -1, event)">&#10094;</button>
                <button class="carousel-arrow right" onclick="moveSlide('{obj.id}', 1, event)">&#10095;</button>
            '''

        html += f'''
        </div>

        <script>
        window.moveSlide = function(id, direction, event) {{
            if (event) {{
                event.preventDefault();
                event.stopPropagation();
            }}

            const track = document.getElementById('carousel-track-' + id);
            const slideWidth = 400;
            const totalSlides = track.children.length;

            if (!track.dataset.index) {{
                track.dataset.index = "0";
            }}

            let currentIndex = parseInt(track.dataset.index);
            let newIndex = currentIndex + direction;

            if (newIndex < 0) {{
                newIndex = totalSlides - 1;
            }} else if (newIndex >= totalSlides) {{
                newIndex = 0;
            }}

            track.style.transform = `translateX(-${{newIndex * slideWidth}}px)`;
            track.dataset.index = newIndex;
        }};
        </script>
        '''

        return mark_safe(html)
    
    @admin.display(description="Produto no Catálogo", ordering="id")
    def catalog_entry_link(self, obj):
        entries = obj.catalog_entries.all()
        if not entries:
            return "-"
        
        links = []
        for entry in entries:
            try:
                url = reverse("admin:catalog_catalogproduct_change", args=[entry.pk])
                links.append(format_html('<a href="{}" style="color:#007bff" title="Ver catálogo">{}</a>', url, entry.name))
            except Exception:
                links.append("Catálogo")
        
        return format_html("<br>".join(links))



    def edit_composition_link(self, obj):
        if hasattr(obj, 'composition'):
            url = reverse("admin:cakes_cakecomposition_change", args=[obj.composition.id])
            return format_html(f"<a class='button' href='{url}'>Editar composição completa</a>")
        return "—"
    edit_composition_link.short_description = "Composição detalhada"
    @admin.display(description="Thumbnail")
    def thumbnail(self, obj):
        cover_image = obj.images.filter(is_cover=True).first()
        if cover_image and cover_image.thumbnail:
            return format_html(
                '''
                <div style="
                    width: 84px; 
                    height: 126px; 
                    background: rgba(255, 255, 255, 0.85); 
                    border-radius: 8px; 
                    box-shadow: 0 1px 4px rgba(0,0,0,0.08); 
                    display: flex; 
                    align-items: center; 
                    justify-content: center;
                    padding: 4px;
                    border: 1px solid #ddd;
                ">
                    <img src="{}" title="{}" width="76" style="max-height: 116px; border-radius: 4px;" />
                </div>
                ''',
                cover_image.thumbnail.url,
                obj.name
            )
        return "—"




    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(
            _has_catalog=Exists(CatalogProduct.objects.filter(cake=OuterRef("pk")))
        )

    @admin.display(description="Catálogo")
    def badge_catalogo(self, obj):
        if getattr(obj, "_has_catalog", False):
            return format_html('<span class="badge bg-success" title="Já incluído no catálogo">Sim</span>')
        return format_html('<span class="badge bg-secondary" title="Ainda não está no catálogo">Não</span>')





# ---------- Admin completo para composição detalhada ---------- #

@admin.register(CakeComposition)
class CakeCompositionAdmin(admin.ModelAdmin):
    list_display = ("id", "cake", "flavor_summary")
    search_fields = ("cake__name",)
    autocomplete_fields = ("cake",)
    inlines = [CakeFlavorInline, CakeIngredientInline, CakeAllergenInline]
    fieldsets = (
        ("Composição", {
            "fields": ("cake",),
        }),
    )
    save_on_top = True

    @admin.display(description="Sabores")
    def flavor_summary(self, obj):
        massas = [f.description for f in obj.flavors.filter(type="massa")]
        recheios = [f.description for f in obj.flavors.filter(type="recheio")]
        coberturas = [f.description for f in obj.flavors.filter(type="cobertura")]

        return format_html(
            "<ul style='margin: 0; padding-left: 18px'>"
            "<li><b>Massa:</b> {}</li>"
            "<li><b>Recheio:</b> {}</li>"
            "<li><b>Cobertura:</b> {}</li>"
            "</ul>",
            ", ".join(massas) or "—",
            ", ".join(recheios) or "—",
            ", ".join(coberturas) or "—"
        )


# ---------- Admins auxiliares ---------- #

#@admin.register(CakeSize)
class CakeImageAdmin(admin.ModelAdmin):
    list_display = ("cake", "image_type_badge", "preview_image", "is_cover")
    list_filter = ("image_type", "cake")
    search_fields = ("cake__name",)

    def preview_image(self, obj):
        if obj.image:
            return format_html(
                '<img src="{}" width="60" style="border-radius: 4px; border: 1px solid #ccc;" />',
                obj.image.url
            )
        return "—"
    preview_image.short_description = "Imagem"

    @admin.display(description="Tipo")
    def image_type_badge(self, obj):
        color_map = {
            "catalogo": "success",
            "principal": "info",
            "galeria": "secondary",
            "detalhe": "warning"
        }
        css = color_map.get(obj.image_type, "light")
        return format_html(
            f'<span class="badge bg-{css}">{obj.get_image_type_display()}</span>'
        )



# ----------------------------------------
# FILTER CUSTOMIZADO: Fit Friendly
# ----------------------------------------
class FitFriendlyFilter(admin.SimpleListFilter):
    title = "Fit"
    parameter_name = "fit"

    def lookups(self, request, model_admin):
        return [("yes", "Sim"), ("no", "Não")]

    def queryset(self, request, queryset):
        value = self.value()
        if value == "yes":
            return queryset.filter(id__in=[obj.id for obj in queryset if obj.is_fit_friendly])
        elif value == "no":
            return queryset.exclude(id__in=[obj.id for obj in queryset if obj.is_fit_friendly])
        return queryset
    

class HighNDFIlter(admin.SimpleListFilter):
    title = "ND elevado"
    parameter_name = "high_nd"

    def lookups(self, request, model_admin):
        return [("yes", "ND ≥ 0.02")]

    def queryset(self, request, queryset):
        if self.value() == "yes":
            return queryset.filter(nutrient_density_index__gte=0.02)
        return queryset




@admin.register(NutritionalInfo)
class NutritionalInfoAdmin(admin.ModelAdmin):
    list_display = (
        "cake",
        "portion_description",
        "energy_kcal",
        "energy_gda_display", 
        "nutritional_summary",
        "risk_badge",
        "fit_icon",
        "nutrient_density_display",
        "total_vd_display",
        "claims_summary",
    )
    readonly_fields = (
        "risk_badge",
        "fit_icon",
        "nutrient_density_display",
        "energy_gda_display",
        "total_vd_display",
        "nutritional_summary_html",
        "energy_gda_percent",
    )
    search_fields = ("cake__name",)
    list_filter = (
        "vd_sodium",
        "vd_total_fats",
        "vd_added_sugars",
        FitFriendlyFilter,
        HighNDFIlter
    )
    ordering = ("-energy_kcal",) 

    fieldsets = (
        ("Informações Básicas", {
            "fields": ("cake", "portion_description", "notes")
        }),
        ("Valor Energético", {
            "fields": (
                "energy_kcal", "energy_kj", "vd_energy",
                "energy_gda_percent", "nutrient_density_display", "risk_badge", "fit_icon"
            )
        }),
        ("Macronutrientes", {
            "fields": (
                "carbohydrates_g", "vd_carbohydrates",
                "proteins_g", "vd_proteins",
                "total_fats_g", "vd_total_fats",
                "saturated_fats_g", "vd_saturated_fats",
                "trans_fats_g", "vd_trans_fats",
                "fiber_g", "vd_fiber",
            )
        }),
        ("Açúcares", {
            "fields": (
                "sugars_g",
                "added_sugars_g", "vd_added_sugars"
            )
        }),
        ("Micronutrientes", {
            "fields": (
                "sodium_mg", "vd_sodium",
                "calcium_mg", "vd_calcium",
                "iron_mg", "vd_iron",
                "potassium_mg", "vd_potassium"
            )
        }),
        ("Resumo Estratégico", {
            "classes": ("collapse",),
            "fields": ("nutritional_summary_html",)
        }),
    )

    @admin.display(description="VD% Total")
    def total_vd_display(self, obj):
        return f"{obj.total_vd_percent}%"

    @admin.display(description="Índice ND")
    def nutrient_density_display(self, obj):
        cor = "#28a745" if obj.nutrient_density_index >= 0.05 else "#ffc107"
        return format_html(
            '<span style="color:{};">{}</span>',
            cor, obj.nutrient_density_index
        )

    @admin.display(description="Risco Nutricional")
    def risk_badge(self, obj):
        cores = {
            "baixo": "#28a745", "moderado": "#ffc107", "alto": "#dc3545"
        }
        icones = {
            "baixo": "fas fa-check-circle",
            "moderado": "fas fa-exclamation-triangle",
            "alto": "fas fa-skull-crossbones"
        }
        return format_html(
            '<b style="background-color:{}; color:white; padding:2px 6px; border-radius:4px;">'
            '<i class="{}" style="margin-right:4px;"></i>{}</b>',
            cores.get(obj.risk_level, "#6c757d"),
            icones.get(obj.risk_level, "fas fa-question"),
            obj.risk_level.upper() if obj.risk_level else "—"
        )

    @admin.display(description="Fit")
    def fit_icon(self, obj):
        if obj.is_fit_friendly:
            return format_html(
                '<i class="fas fa-dumbbell" style="color:#28a745;" title="Fit Friendly"></i>'
            )
        return format_html('<span title="Não é Fit Friendly">—</span>')

    @admin.display(description="Resumo Estratégico")
    def nutritional_summary(self, obj):
        return format_html(
            '<div style="line-height: 1.5;">'
            '<b>{} kcal</b><br>'
            'VD <b>{}%</b><br>'
            'ND <b>{}</b><br>'
            '{}'
            '</div>',
            obj.energy_kcal,
            obj.total_vd_percent,
            obj.nutrient_density_index,
            obj.risk_level.upper()
        )

    @admin.display(description="Alegações")
    def claims_summary(self, obj):
        return ", ".join(obj.suggested_claims) if obj.suggested_claims else "—"

    @admin.display(description="Resumo Detalhado")
    def nutritional_summary_html(self, obj):
        claims = ", ".join(obj.suggested_claims) or "Sem alegações"
        return format_html(
            """
            <ul>
                <li><b>Porção:</b> {}</li>
                <li><b>Kcal:</b> {} | <b>GDA%:</b> {}%</li>
                <li><b>Risco:</b> {}</li>
                <li><b>Fit Friendly:</b> {}</li>
                <li><b>NDI:</b> {}</li>
                <li><b>VD% total:</b> {}%</li>
                <li><b>Alegações:</b> {}</li>
            </ul>
            """,
            obj.portion_description,
            obj.energy_kcal or "—",
            obj.energy_gda_percent or "—",
            obj.risk_level or "—",
            "Sim" if obj.is_fit_friendly else "Não",
            obj.nutrient_density_index or "—",
            obj.total_vd_percent or "—",
            claims
        )

    @admin.display(description="GDA%", ordering="energy_kcal")
    def energy_gda_display(self, obj):
        valor = obj.energy_gda_percent or 0
        cor = "#28a745" if valor <= 15 else "#ffc107" if valor <= 30 else "#dc3545"
        return format_html(
            '<span style="background-color:{}; color:white; padding:2px 6px; border-radius:4px;">{}%</span>',
            cor,
            valor
        )




    @admin.display(description="VD% Total")
    def total_vd_display(self, obj):
        val = obj.total_vd_percent or 0
        if val >= 90:
            cor = "#28a745"  # verde
        elif val >= 70:
            cor = "#ffc107"  # amarelo
        else:
            cor = "#6c757d"  # cinza
        return format_html('<b style="color:{};">{}%</b>', cor, val)

