from django import template

from painel import financeiro, mercadoria

register = template.Library()


@register.inclusion_tag("painel/inc_saldos.html")
def saldos_cabecalho():
    r = financeiro.resumo(30)
    return {"t": r["total"], "var": r["var"]}


@register.simple_tag
def total_alertas():
    return len(mercadoria.alertas())
