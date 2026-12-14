from django.conf import settings


def carrinho(request):
    itens = request.session.get("carrinho", {})
    return {
        "carrinho_qtd": sum(itens.values()),
        "whatsapp_loja": settings.WHATSAPP_NUMERO_LOJA,
    }
