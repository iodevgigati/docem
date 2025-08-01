from django import forms
from django.core.exceptions import ValidationError
from stock.models import StockMovement, StockMovementType, StockItem, StockLocation, StockLocationType
from django import forms


class StockMovementAdminForm(forms.ModelForm):
    class Meta:
        model = StockMovement
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        instance = kwargs.get("instance")

        # 🔹 Ajuda dinâmica com estoque atual
        if instance and instance.stock_item:
            estoque = instance.stock_item.quantity
            unidade = instance.stock_item.unit_of_measure
            self.fields["quantity"].help_text = f"Estoque atual: {estoque} {unidade}"

        elif "stock_item" in self.data:
            try:
                stock_item_id = self.data.get("stock_item")
                stock_item = StockItem.objects.get(id=stock_item_id)
                estoque = stock_item.quantity
                unidade = stock_item.unit_of_measure
                self.fields["quantity"].help_text = f"Estoque atual: {estoque} {unidade}"
            except StockItem.DoesNotExist:
                pass

        # 🛈 Ajuda contextual para o usuário
        self.fields["quantity"].help_text = self.fields["quantity"].help_text or "Informe uma quantidade positiva."
        self.fields["adjustment_reason"].help_text = "Obrigatório somente para ajustes manuais."
        self.fields["source_location"].help_text = "Obrigatório em saídas e transferências."
        self.fields["destination_location"].help_text = "Obrigatório em entradas e transferências."
        self.fields["notes"].help_text = "Se estiver editando e alterar algum campo, justifique aqui."

    def clean(self):
        cleaned_data = super().clean()
        stock_item = cleaned_data.get("stock_item")
        movement_type = cleaned_data.get("movement_type")
        quantity = cleaned_data.get("quantity")
        notes = cleaned_data.get("notes")
        adjustment_reason = cleaned_data.get("adjustment_reason")
        source_location = cleaned_data.get("source_location")
        destination_location = cleaned_data.get("destination_location")

        # -------------------------------
        # ❌ 1. Bloqueia saídas acima do estoque atual
        # -------------------------------
        if stock_item and movement_type in [
            StockMovementType.OUTBOUND,
            StockMovementType.PRODUCTION_INPUT,
            StockMovementType.TRANSFER
        ]:
            available = stock_item.quantity
            if quantity and quantity > available:
                raise ValidationError({
                    "quantity": f"❌ A quantidade ({quantity}) excede o estoque disponível ({available})."
                })

        # -------------------------------
        # ❌ 2. Quantidade não pode ser 0 ou negativa
        # -------------------------------
        if quantity is not None and quantity <= 0:
            raise ValidationError({
                "quantity": "❌ A quantidade deve ser maior que zero."
            })

        # -------------------------------
        # ⚠️ 3. Motivo de ajuste obrigatório para ajustes manuais
        # -------------------------------
        if movement_type == StockMovementType.ADJUSTMENT and not adjustment_reason:
            raise ValidationError({
                "adjustment_reason": "⚠️ Para ajustes, selecione o motivo do ajuste."
            })

        # -------------------------------
        # ⚠️ 4. Source location obrigatório em saídas/transferências
        # -------------------------------
        if movement_type in [StockMovementType.OUTBOUND, StockMovementType.TRANSFER] and not source_location:
            raise ValidationError({
                "source_location": "⚠️ Campo obrigatório para esse tipo de movimentação."
            })

        # -------------------------------
        # ⚠️ 5. Destination location obrigatório em entradas/transferências
        # -------------------------------
        if movement_type in [StockMovementType.INBOUND, StockMovementType.TRANSFER] and not destination_location:
            raise ValidationError({
                "destination_location": "⚠️ Campo obrigatório para esse tipo de movimentação."
            })

        # -------------------------------
        # ✏️ 6. Justificativa obrigatória se houve edição crítica
        # -------------------------------
        if self.instance.pk:
            campos_criticos = {
                "quantity", "movement_type", "stock_item",
                "source_location", "destination_location"
            }

            alterados = set(self.changed_data)
            if campos_criticos.intersection(alterados):
                if not notes:
                    raise ValidationError({
                        "notes": "⚠️ Por favor, justifique a alteração no campo 'Observações'."
                    })

        return cleaned_data

class StockLocationAdminForm(forms.ModelForm):
    class Meta:
        model = StockLocation
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        tipo = self.initial.get("type") or self.data.get("type") or StockLocationType.SHELF

        help_by_type = {
            StockLocationType.FREEZER: "⚠️ Use para armazenamento refrigerado ou congelado. Controle de temperatura necessário.",
            StockLocationType.OUTDOOR: "🌤️ Local externo sujeito a intempéries.",
            StockLocationType.ROOM: "🏠 Sala ampla para armazenamento geral.",
            StockLocationType.SHELF: "📚 Estante ou prateleira de fácil acesso.",
            StockLocationType.COOLER: "❄️ Câmara refrigerada para itens perecíveis.",
        }

        self.fields["type"].help_text = help_by_type.get(tipo, "")
        self.fields["reference"].help_text = (
            "Referência visual ou código físico do local (ex: 'Corredor A, Estante 3')."
        )
        self.fields["capacity_m3"].help_text = (
            "Capacidade cúbica do local em metros cúbicos (m³). "
            "Exemplo: 2.5 m³ = 2500 litros. Pode ser deixado em branco se irrelevante."
        )
        self.fields["tags"].help_text = (
            "Palavras-chave para facilitar a busca e o agrupamento por finalidade ou localização."
        )

    def clean_capacity_m3(self):
        capacity = self.cleaned_data.get("capacity_m3")
        if capacity is not None and capacity <= 0:
            raise ValidationError("A capacidade deve ser maior que zero ou deixada em branco.")
        return capacity

    def clean(self):
        cleaned_data = super().clean()
        tipo = cleaned_data.get("type")
        nome = cleaned_data.get("name")
        capacidade = cleaned_data.get("capacity_m3")
        responsavel = cleaned_data.get("responsible")
        referencia = cleaned_data.get("reference")
        tags = cleaned_data.get("tags")
        has_expired_items = cleaned_data.get("has_expired_items")

        erros = {}

        # 🔸 1. Responsável obrigatório em locais críticos
        if tipo in [StockLocationType.FREEZER, StockLocationType.COOLER] and not responsavel:
            erros["responsible"] = "Obrigatório para locais refrigerados ou congelados."

        # 🔸 2. Referência física em locais internos
        if tipo in [StockLocationType.ROOM, StockLocationType.SHELF] and not referencia:
            erros["reference"] = "Informe a localização física (ex: 'Estante A2')."

        # 🔸 3. Nome com 'palete' exige capacidade
        if nome and "palete" in nome.lower() and not capacidade:
            erros["capacity_m3"] = "Locais com 'palete' no nome devem ter capacidade definida."

        # 🔸 4. Locais externos não devem conter itens vencidos
        if tipo == StockLocationType.OUTDOOR and has_expired_items:
            erros["has_expired_items"] = "Locais externos não devem conter itens vencidos. Verifique o estoque."

        # 🔸 5. Tags obrigatórias em locais genéricos
        if nome and any(p in nome.lower() for p in ["multi", "misto", "compartilhado"]) and not tags:
            erros["tags"] = "Informe tags para facilitar a organização de locais com múltiplas finalidades."

        if erros:
            raise ValidationError(erros)

        return cleaned_data