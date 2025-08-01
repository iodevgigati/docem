# supplies/forms.py

from django import forms
from django.core.exceptions import ValidationError
from suppliers.models import Supplier
from .models import SupplyItem


class SupplyItemForm(forms.ModelForm):
    class Meta:
        model = SupplyItem
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # 🔎 Otimiza busca de fornecedores com localizações
        self.fields["suppliers"].queryset = Supplier.objects.prefetch_related("locations")

        def label_from_instance(supplier):
            locations = supplier.locations.all()
            if not locations:
                return supplier.name
            cities = ", ".join(l.city for l in locations[:2])
            if locations.count() > 2:
                cities += f" +{locations.count() - 2}..."
            return f"{supplier.name} [{cities}]"

        self.fields["suppliers"].label_from_instance = label_from_instance

        # 🛈 Ajuda contextual por campo
        self.fields["sku"].help_text = "Código interno único. Pode ser gerado automaticamente se vazio."
        self.fields["barcode"].help_text = "Código de barras padrão EAN (13 dígitos)."
        self.fields["description"].help_text = "Descrição resumida do produto ou insumo."
        self.fields["category"].help_text = "Categoria comercial para organização (ex: Farinhas, Embalagens...)."
        self.fields["unit_of_measure"].help_text = "Unidade padrão para cálculo e estoque (ex: kg, g, un)."
        self.fields["expiration_control"].help_text = "Marque se o item exige controle de validade."
        self.fields["batch_control"].help_text = "Marque se o item precisa ser rastreado por lote."
        self.fields["origin_country"].help_text = "País de origem do item (pode afetar rotulagem e legislação)."
        self.fields["regulatory_code"].help_text = "Código ANVISA ou equivalente, se aplicável."
        self.fields["tags"].help_text = "Palavras-chave úteis para busca e agrupamento (ex: orgânico, vegano...)."

    def clean_barcode(self):
        barcode = self.cleaned_data.get("barcode")
        if barcode and len(barcode) not in [8, 12, 13, 14]:
            raise ValidationError("Código de barras deve conter 8, 12, 13 ou 14 dígitos.")
        return barcode

    def clean(self):
        cleaned_data = super().clean()

        name = cleaned_data.get("name")
        expiration_control = cleaned_data.get("expiration_control")
        batch_control = cleaned_data.get("batch_control")
        suppliers = cleaned_data.get("suppliers")
        regulatory_code = cleaned_data.get("regulatory_code")
        origin_country = cleaned_data.get("origin_country")

        errors = {}

        # 🚫 1. Nome obrigatório com no mínimo 3 caracteres
        if name and len(name.strip()) < 3:
            errors["name"] = "O nome deve conter pelo menos 3 caracteres."

        # ⚠️ 2. Itens perecíveis devem ter país de origem e código regulatório
        if expiration_control and (not regulatory_code or not origin_country):
            if not regulatory_code:
                errors["regulatory_code"] = "Obrigatório para itens com validade controlada."
            if not origin_country:
                errors["origin_country"] = "Obrigatório para itens com validade controlada."

        # ⚠️ 3. Fornecedores obrigatórios para itens rastreáveis
        if batch_control and not suppliers:
            errors["suppliers"] = "Informe pelo menos um fornecedor para itens com controle de lote."

        if errors:
            raise ValidationError(errors)

        return cleaned_data
