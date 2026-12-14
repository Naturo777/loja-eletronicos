from decimal import Decimal

from django import template

register = template.Library()


@register.filter
def brl(valor):
    try:
        v = Decimal(valor)
    except Exception:
        return valor
    sinal = "-" if v < 0 else ""
    return f"{sinal}R$ {abs(v):,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


@register.filter
def brl_curto(valor):
    v = float(valor or 0)
    sinal = "-" if v < 0 else ""
    v = abs(v)
    if v >= 1_000_000:
        return f"{sinal}R$ {v / 1_000_000:.2f} mi".replace(".", ",")
    if v >= 1_000:
        return f"{sinal}R$ {v / 1_000:.1f} mil".replace(".", ",")
    return f"{sinal}R$ {v:.0f}"


@register.filter
def pix(valor):
    return brl(Decimal(valor) * Decimal("0.95"))


@register.filter
def parcela(valor):
    return brl(Decimal(valor) / 10)


@register.filter
def pct(valor, casas=1):
    if valor is None:
        return "—"
    v = float(valor)
    return (f"{'+' if v > 0 else ''}{v:.{casas}f}%").replace(".", ",")


@register.filter
def porcento(parte, todo):
    try:
        return round(float(parte) / float(todo) * 100) if float(todo) else 0
    except (TypeError, ValueError):
        return 0


@register.inclusion_tag("inc/estrelas.html")
def estrelas(media, total=None):
    media = float(media or 0)
    cheias = int(round(media))
    return {"cheias": range(cheias), "vazias": range(5 - cheias), "media": media, "total": total}
