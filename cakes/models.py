#cakes\models.py
import uuid
from django.db import models
from django.template.defaultfilters import slugify
from django.core.validators import MinValueValidator
from commons.enums import ImageType
from supplies.models import SupplyItem
from decimal import Decimal
from commons.enums import UnitOfMeasureEnum
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from PIL import Image
from io import BytesIO
from django.core.files.base import ContentFile
import os 

User = get_user_model()




class CakeSizeType(models.TextChoices):
    SMALL = "pequeno", "Pequeno"
    MEDIUM = "medio", "Médio"
    LARGE = "grande", "Grande"

# -------------------------
# Categorias de bolo
# -------------------------
class CakeCategory(models.TextChoices):
    CHOCOLATE = 'chocolate', 'Bolos de Chocolate'
    BRANCOS = 'brancos', 'Bolos Brancos'
    ZERO_ACUCAR = 'zero_acucar', 'Bolos Zero Açúcar'
    CASEIROS = 'caseiros', 'Bolos Caseiros'
    CASAMENTO = 'casamento', 'Bolos de Casamento'
    ANIVERSARIO = 'aniversario', 'Bolos de Aniversário'
    INFANTIL = 'infantil', 'Bolos Infantis'
    TEMATICOS = 'tematicos', 'Bolos Temáticos'
    GOURMET = 'gourmet', 'Bolos Gourmet'
    NAKED_CAKE = 'naked_cake', 'Naked Cakes'
    RED_VELVET = 'red_velvet', 'Red Velvet'
    RELIGIOSOS = 'religiosos', 'Bolos Religiosos'
    OUTROS = 'outros', 'Outros'


class CakeOccasion(models.TextChoices):
    ANIVERSARIO = 'aniversario', 'Aniversário'
    CASAMENTO = 'casamento', 'Casamento'
    BATIZADO = 'batizado', 'Batizado'
    COMUNHAO = 'comunhao', 'Primeira Comunhão'
    CRISMA = 'crisma', 'Crisma'
    CHA_BEBE = 'cha_bebe', 'Chá de Bebê'
    CASUAL = 'casual', 'Celebração Casual'
    CORPORATIVO = 'corporativo', 'Corporativo'
    OUTROS = 'outros', 'Outros'

class CakeType(models.TextChoices):
    COMERCIAL = "comercial", "Comercial"
    ENCOMENDA = "encomenda", "Sob Encomenda"
    KIT_FESTA = "kit_festa", "Kit Festa"
    EXIBICAO = "exibicao", "Exibição (vitrine)"




# -------------------------
# Entidade Principal: Cake
# -------------------------
class Cake(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField("Nome", max_length=100)
    description = models.TextField("Descrição")
    category = models.CharField("Categoria", max_length=20, choices=CakeCategory.choices)
    theme = models.CharField("Tema do Bolo", max_length=100, blank=True, null=True)
    occasion = models.CharField("Ocasião", max_length=30, choices=CakeOccasion.choices, default=CakeOccasion.OUTROS)
    highlight_age = models.PositiveIntegerField("Idade em destaque", blank=True, null=True)
    has_topper = models.BooleanField("Possui topper decorativo", default=False)
    has_candles = models.BooleanField("Inclui velas", default=False)
    decoration_notes = models.TextField("Detalhes da decoração", blank=True, null=True)
    cake_type = models.CharField("Tipo de bolo", max_length=20, choices=CakeType.choices, default=CakeType.COMERCIAL)
    customizable = models.BooleanField("Personalizável", default=False)
    estimated_weight_kg = models.DecimalField("Peso estimado (kg)", max_digits=5, decimal_places=2, null=True, blank=True)
    is_available_for_delivery = models.BooleanField("Disponível para entrega", default=True)
    is_available_for_pickup = models.BooleanField("Disponível para retirada", default=True)
    production_time_days = models.PositiveIntegerField("Tempo de produção (dias)", default=1)
    is_active = models.BooleanField("Ativo", default=True)
    internal_notes = models.TextField("Notas internas", null=True, blank=True)
    slug = models.SlugField(unique=True, blank=True)
    created_at = models.DateTimeField("Criado em", auto_now_add=True)
    updated_at = models.DateTimeField("Atualizado em", auto_now=True)
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="+")
    last_modified_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="+")
    is_preparable = models.BooleanField("Disponível para produção interna", default=True)
    production_notes = models.TextField("Instruções de produção", blank=True, null=True)
    tech_sheet_version = models.CharField("Versão da ficha", max_length=20, blank=True, null=True)



    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name
    
    def get_composition_summary(self):
        if not hasattr(self, "composition"):
            return "-"
        massas = [f.description for f in self.composition.flavors.filter(type="massa")]
        recheios = [f.description for f in self.composition.flavors.filter(type="recheio")]
        return f"Massa: {', '.join(massas)} | Recheio: {', '.join(recheios)}"


    @property
    def get_catalog_image(self):
        if not self.images.exists():
            return None
        return (
            self.images.filter(image_type=ImageType.CATALOGO).first()
            or self.images.filter(is_cover=True).first()
            or self.images.first()
        )

    @property
    def has_catalog_image(self):
        return self.get_catalog_image is not None
    
    @property
    def catalog_image_thumb(self):
        image = self.get_catalog_image
        if image and hasattr(image, "image"):
            return format_html('<img src="{}" width="80" style="border-radius:6px;" />', image.image.url)
        return format_html('<span style="opacity:0.5;">—</span>')
    
    @property
    def tem_catalogo(self):
        return self.catalog_product is not None

    
    @property
    def catalog_product(self):
        if hasattr(self, "_prefetched_objects_cache") and "catalog_entries" in self._prefetched_objects_cache:
            return next(iter(self.catalog_entries.all()), None)
        return self.catalog_entries.first()
    
    @property
    def weight_range_description(self):
        if self.estimated_weight_kg:
            if self.estimated_weight_kg < 0.5:
                return "Pequeno"
            elif self.estimated_weight_kg <= 1.5:
                return "Médio"
            return "Grande"
        return "Indefinido"
    
    @property
    def highlighted_claims(self):
        if hasattr(self, "nutritional_info"):
            return self.nutritional_info.suggested_claims
        return []
    
    @property
    def tag_list(self):
        return [tag.name for tag in self.tags.all()]
    
    @property
    def label_comercial(self):
        labels = []
        if self.customizable:
            labels.append("🎨 Personalizável")
        if self.is_preparable:
            labels.append("🏭 Produção Interna")
        if self.cake_type == CakeType.KIT_FESTA:
            labels.append("🎁 Kit Festa")
        return " | ".join(labels)
    



class CakeTag(models.Model):
    cake = models.ForeignKey(Cake, on_delete=models.CASCADE, related_name="tags")
    name = models.CharField("Tag", max_length=50)

    def __str__(self):
        return self.name
    

# -------------------------
# Composição
# -------------------------
class CakeComposition(models.Model):
    cake = models.OneToOneField(Cake, on_delete=models.CASCADE, related_name='composition')
    def __str__(self):
        return f"Composição de {self.cake.name}"
    
class CakeFlavor(models.Model):
    FLAVOR_TYPES = [
        ("massa", "Massa"),
        ("recheio", "Recheio"),
        ("cobertura", "Cobertura"),
    ]
    composition = models.ForeignKey(CakeComposition, on_delete=models.CASCADE, related_name="flavors")
    type = models.CharField("Tipo", max_length=20, choices=FLAVOR_TYPES)
    description = models.CharField("Descrição", max_length=100)

    def __str__(self):
        return f"{self.get_type_display()}: {self.description}"

class CakeIngredient(models.Model):
    composition = models.ForeignKey("CakeComposition", on_delete=models.CASCADE, related_name="ingredients")

    supply_item = models.ForeignKey(SupplyItem, on_delete=models.PROTECT, related_name="used_in_cakes")
    quantity = models.DecimalField(
        "Quantidade usada",
        max_digits=8,
        decimal_places=3,
        validators=[MinValueValidator(Decimal("0.001"))],
        null=True,
        blank=True,
    )

    unit = models.CharField(
        "Unidade de medida",
        max_length=10,
        choices=UnitOfMeasureEnum.choices,
        default=UnitOfMeasureEnum.GRAM
    )
    notes = models.CharField("Notas adicionais", max_length=200, blank=True)

    class Meta:
        verbose_name = "Ingrediente do Bolo"
        verbose_name_plural = "Ingredientes do Bolo"

    def __str__(self):
        return f"{self.supply_item.name} – {self.quantity} {self.unit.symbol}"

    @property
    def unit_cost(self):
        """Retorna o custo unitário do insumo conforme unidade."""
        return self.supply_item.get_unit_cost(self.unit)

    @property
    def total_cost(self):
        """Custo total proporcional para a quantidade usada."""
        unit_cost = self.unit_cost
        return unit_cost * self.quantity if unit_cost else None

class CakeAllergen(models.Model):
    composition = models.ForeignKey(CakeComposition, on_delete=models.CASCADE, related_name="allergens")
    name = models.CharField("Alergênico", max_length=50, choices=[
        ("gluten", "Glúten"),
        ("lactose", "Lactose"),
        ("castanhas", "Castanhas"),
        ("ovos", "Ovos"),
        ("soja", "Soja"),
    ])
    present = models.BooleanField("Presente")

    def __str__(self):
        return f"{self.name} - {'Sim' if self.present else 'Não'}"

# -------------------------
# Tamanhos disponíveis (sem preço)
# -------------------------
class CakeSize(models.Model):
    cake = models.ForeignKey("Cake", on_delete=models.CASCADE, related_name="sizes")
    description = models.CharField(
        max_length=20,
        choices=CakeSizeType.choices,
        default=CakeSizeType.MEDIUM,
        verbose_name="Tamanho"
    )
    serves = models.PositiveIntegerField(verbose_name="Serve (pessoas)")


# -------------------------
# Imagens
# -------------------------

class CakeImage(models.Model):
    cake = models.ForeignKey("Cake", on_delete=models.CASCADE, related_name='images')
    image = models.ImageField("Imagem", upload_to="cakes/", null=True, blank=True)
    thumbnail = models.ImageField("Miniatura", upload_to="cakes/thumbnails/", null=True, blank=True, editable=False)
    image_type = models.CharField("Tipo", max_length=20, choices=ImageType.choices)
    is_cover = models.BooleanField("Imagem de capa", default=False)

    def __str__(self):
        tipo = self.get_image_type_display()
        return f"{tipo} - {self.cake_id}" + (" [CAPA]" if self.is_cover else "")


    def generate_thumbnail(self):
        if not self.image:
            return

        img = Image.open(self.image)
        img = img.convert("RGB")  # Evita erros com imagens com canal alfa

        # Proporção 2:3 com largura máxima de 160px
        max_width = 160
        w_percent = (max_width / float(img.size[0]))
        h_size = int((float(img.size[1]) * float(w_percent)))
        img = img.resize((max_width, h_size), Image.LANCZOS)

        thumb_io = BytesIO()
        img.save(thumb_io, format="JPEG", quality=85)
        filename = os.path.splitext(os.path.basename(self.image.name))[0]
        self.thumbnail.save(f"{filename}_thumb.jpg", ContentFile(thumb_io.getvalue()), save=False)

# -------------------------
# Informações nutricionais
# -------------------------
class NutritionalInfo(models.Model):
    cake = models.OneToOneField(Cake, on_delete=models.CASCADE, related_name='nutritional_info')
    portion_description = models.CharField("Descrição da porção", max_length=100, default="Porção de 100g (1 fatia)")
    energy_kcal = models.PositiveIntegerField("Valor energético (kcal)")
    energy_kj = models.PositiveIntegerField("Valor energético (kJ)")
    carbohydrates_g = models.DecimalField("Carboidratos (g)", max_digits=5, decimal_places=2)
    proteins_g = models.DecimalField("Proteínas (g)", max_digits=5, decimal_places=2)
    total_fats_g = models.DecimalField("Gorduras totais (g)", max_digits=5, decimal_places=2)
    saturated_fats_g = models.DecimalField("Gorduras saturadas (g)", max_digits=5, decimal_places=2)
    trans_fats_g = models.DecimalField("Gorduras trans (g)", max_digits=5, decimal_places=2)
    vd_trans_fats = models.PositiveIntegerField("VD% Gorduras trans", default=0)
    fiber_g = models.DecimalField("Fibra alimentar (g)", max_digits=5, decimal_places=2)
    sodium_mg = models.PositiveIntegerField("Sódio (mg)")
    vd_energy = models.PositiveIntegerField("VD% Energia", default=0)
    vd_carbohydrates = models.PositiveIntegerField("VD% Carboidratos", default=0)
    vd_proteins = models.PositiveIntegerField("VD% Proteínas", default=0)
    vd_total_fats = models.PositiveIntegerField("VD% Gorduras totais", default=0)
    vd_saturated_fats = models.PositiveIntegerField("VD% Gorduras saturadas", default=0)
    vd_fiber = models.PositiveIntegerField("VD% Fibra alimentar", default=0)
    vd_sodium = models.PositiveIntegerField("VD% Sódio", default=0)
    sugars_g = models.DecimalField("Açúcares totais (g)", max_digits=5, decimal_places=2, null=True, blank=True)
    added_sugars_g = models.DecimalField("Açúcares adicionados (g)", max_digits=5, decimal_places=2, null=True, blank=True)
    vd_added_sugars = models.PositiveIntegerField("VD% Açúcares adicionados", default=0)
    calcium_mg = models.PositiveIntegerField("Cálcio (mg)", null=True, blank=True)
    vd_calcium = models.PositiveIntegerField("VD% Cálcio", default=0)
    iron_mg = models.DecimalField("Ferro (mg)", max_digits=4, decimal_places=2, null=True, blank=True)
    vd_iron = models.PositiveIntegerField("VD% Ferro", default=0)
    potassium_mg = models.PositiveIntegerField("Potássio (mg)", null=True, blank=True)
    vd_potassium = models.PositiveIntegerField("VD% Potássio", default=0)
    notes = models.TextField("Observações nutricionais", blank=True, null=True)




    def __str__(self):
        return f"Info Nutricional de {self.cake.name}"
    
    def clean(self):
        if self.trans_fats_g > self.total_fats_g:
            raise ValidationError("Gorduras trans não podem exceder as gorduras totais.")
        if self.added_sugars_g and self.sugars_g and self.added_sugars_g > self.sugars_g:
            raise ValidationError("Açúcares adicionados não podem exceder o total de açúcares.")

    
    @property
    def is_low_sodium(self):
        return self.sodium_mg < 120

    @property
    def is_high_fiber(self):
        return self.fiber_g >= 2.5

    @property
    def calories_per_portion(self):
        return self.energy_kcal
    
    @property
    def high_sodium_alert(self):
        return self.sodium_mg > 400  # >400mg por porção geralmente é considerado alto
    
    @property
    def is_fit_friendly(self):
        try:
            return all([
                self.vd_total_fats is not None and self.vd_total_fats < 20,
                self.vd_saturated_fats is not None and self.vd_saturated_fats < 10,
                self.vd_added_sugars is not None and self.vd_added_sugars < 10,
                self.sodium_mg is not None and self.sodium_mg < 300,
            ])
        except Exception:
            return False

    
    @property
    def nutrient_density_index(self):
        try:
            if self.proteins_g is None or self.fiber_g is None or self.energy_kcal in (None, 0):
                return 0
            return round((float(self.proteins_g) + float(self.fiber_g)) / self.energy_kcal, 3)
        except Exception:
            return 0


    @property
    def has_nutritional_risks(self):
        return any([
            self.vd_total_fats > 40,
            self.vd_saturated_fats > 40,
            self.vd_sodium > 40,
            self.vd_added_sugars > 40,
        ])
    
    @property
    def total_vd_percent(self):
        try:
            return sum([
                self.vd_carbohydrates or 0,
                self.vd_proteins or 0,
                self.vd_total_fats or 0,
                self.vd_saturated_fats or 0,
                self.vd_sodium or 0,
                self.vd_fiber or 0,
                self.vd_added_sugars or 0,
            ])
        except Exception:
            return 0

    
    @property
    def risk_level(self) -> str:
        if self.has_nutritional_risks:
            return "alto"
        elif self.is_fit_friendly:
            return "baixo"
        return "moderado"
    
    @property
    def suggested_claims(self) -> list[str]:
        claims = []

        if self.vd_proteins is not None and self.vd_proteins >= 15:
            claims.append("Fonte de proteínas")
        if self.fiber_g is not None and self.fiber_g >= 2.5:
            claims.append("Fonte de fibras")
        if self.sodium_mg is not None and self.sodium_mg < 120:
            claims.append("Baixo teor de sódio")
        if self.vd_added_sugars is not None and self.vd_added_sugars < 5:
            claims.append("Baixo em açúcares adicionados")

        return claims

    
    @property
    def energy_gda_percent(self):
        """
        Retorna o percentual da GDA (Guideline Daily Amount) de energia,
        assumindo 2000 kcal como referência padrão.
        """
        if self.energy_kcal is None:
            return 0
        return round((self.energy_kcal / 2000) * 100, 1)


    
    @property
    def is_complete(self):
        required = [
            self.energy_kcal, self.carbohydrates_g, self.proteins_g,
            self.total_fats_g, self.fiber_g, self.sodium_mg
        ]
        return all(val is not None for val in required)
    
    @property
    def summary_dict(self) -> dict:
        return {
            "porcao": self.portion_description,
            "kcal": self.energy_kcal,
            "carboidratos_g": float(self.carbohydrates_g),
            "proteinas_g": float(self.proteins_g),
            "gorduras_totais_g": float(self.total_fats_g),
            "gorduras_saturadas_g": float(self.saturated_fats_g),
            "gorduras_trans_g": float(self.trans_fats_g),
            "fibras_g": float(self.fiber_g),
            "sodio_mg": self.sodium_mg,
            "acucares_totais_g": float(self.sugars_g or 0),
            "acucares_adicionados_g": float(self.added_sugars_g or 0),
            "calcio_mg": self.calcium_mg or 0,
            "ferro_mg": float(self.iron_mg or 0),
            "potassio_mg": self.potassium_mg or 0,
            "vd": {
                "energia": self.vd_energy,
                "carboidratos": self.vd_carbohydrates,
                "proteinas": self.vd_proteins,
                "gorduras_totais": self.vd_total_fats,
                "gorduras_saturadas": self.vd_saturated_fats,
                "gorduras_trans": self.vd_trans_fats,
                "fibras": self.vd_fiber,
                "sodio": self.vd_sodium,
                "acucares_adicionados": self.vd_added_sugars,
                "calcio": self.vd_calcium,
                "ferro": self.vd_iron,
                "potassio": self.vd_potassium,
            },
            "fit": self.is_fit_friendly,
            "alerta": self.has_nutritional_risks,
            "ndi": self.nutrient_density_index,
            "vd_total": self.total_vd_percent,
        }









    
