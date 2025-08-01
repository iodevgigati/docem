# production/views.py
import qrcode
import base64
from io import BytesIO
from django.shortcuts import get_object_or_404, render
from django.utils import timezone
from production.models import ProductionOrder

def generate_qr_code(url: str) -> str:
    """
    Gera uma imagem QR Code em base64 a partir de uma URL.
    """
    qr = qrcode.make(url)
    buffer = BytesIO()
    qr.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode()
    return f"data:image/png;base64,{encoded}"


def print_production_document(request, pk):
    """
    Gera a visualização do documento de ordem de produção para impressão.
    """
    order = get_object_or_404(ProductionOrder, pk=pk)
    order_url = request.build_absolute_uri(order.get_absolute_url())
    qr_code_base64 = generate_qr_code(order_url)

    context = {
        "order": order,
        "qr_code_url": qr_code_base64,
        "now": timezone.now(),
    }
    return render(request, "production/print_production_document.html", context)
