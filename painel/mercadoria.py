"""Acompanhamento de mercadoria: velas diárias de estoque, giro e alertas."""
from datetime import timedelta

from django.db.models import Sum
from django.utils import timezone

from loja.models import ItemPedido, MovimentoEstoque, Pedido, Produto


def velas_estoque(produto, dias=90):
    """Uma vela por dia: abertura, máxima, mínima e fechamento do estoque, mais entradas e saídas."""
    hoje = timezone.localdate()
    inicio = hoje - timedelta(days=dias - 1)
    movs = list(MovimentoEstoque.objects.filter(produto=produto).order_by("criado_em", "id"))
    antes = [m for m in movs if timezone.localtime(m.criado_em).date() < inicio]
    if antes:
        saldo = antes[-1].saldo_apos
    elif movs:  # estoque antes do primeiro movimento do período
        m = movs[0]
        saldo = m.saldo_apos - m.quantidade if m.tipo == "entrada" else m.saldo_apos + m.quantidade
    else:
        saldo = produto.estoque
    por_dia = {}
    for m in movs:
        d = timezone.localtime(m.criado_em).date()
        if d >= inicio:
            por_dia.setdefault(d, []).append(m)
    velas, dia = [], inicio
    while dia <= hoje:
        abertura = saldo
        saldos = [abertura]
        entradas = saidas = 0
        for m in por_dia.get(dia, []):
            saldos.append(m.saldo_apos)
            if m.tipo == "entrada":
                entradas += m.quantidade
            else:
                saidas += m.quantidade
        saldo = saldos[-1]
        velas.append({"data": dia.isoformat(), "o": abertura, "h": max(saldos), "l": min(saldos), "c": saldo,
                      "entradas": entradas, "saidas": saidas})
        dia += timedelta(days=1)
    return velas


def vendidos_por_produto(dias):
    inicio = timezone.now() - timedelta(days=dias)
    return dict(ItemPedido.objects.exclude(pedido__status="cancelado")
                .filter(pedido__criado_em__gte=inicio)
                .values_list("produto").annotate(q=Sum("quantidade")))


def lista_acompanhamento():
    """Produtos agrupados por categoria com estoque, vendas em 7 dias e variação contra os 7 dias anteriores."""
    v7 = vendidos_por_produto(7)
    v14 = vendidos_por_produto(14)
    grupos = {}
    for p in Produto.objects.filter(ativo=True).select_related("categoria").order_by("categoria__nome", "nome"):
        atual = v7.get(p.id, 0)
        anterior = v14.get(p.id, 0) - atual
        variacao = ((atual - anterior) / anterior * 100) if anterior else (100.0 if atual else 0.0)
        giro_dia = v14.get(p.id, 0) / 14
        cobertura = (p.estoque / giro_dia) if giro_dia else None
        grupos.setdefault(p.categoria.nome, []).append({
            "p": p, "vendas7": atual, "variacao": variacao,
            "cobertura": round(cobertura) if cobertura is not None else None,
        })
    return grupos


def alertas():
    hoje = timezone.localdate()
    itens = []
    for p in Produto.objects.filter(ativo=True, estoque=0):
        itens.append({"nivel": "critico", "titulo": f"{p.nome} esgotado", "detalhe": "Sem unidades para venda", "produto": p})
    for p in Produto.objects.filter(ativo=True, estoque__gt=0).order_by("estoque"):
        if p.estoque <= p.estoque_minimo:
            itens.append({"nivel": "atencao", "titulo": f"{p.nome} abaixo do mínimo",
                          "detalhe": f"{p.estoque} un. (mínimo {p.estoque_minimo})", "produto": p})
    atrasados = Pedido.objects.exclude(status__in=["entregue", "cancelado"]).filter(previsao_entrega__lt=hoje)
    for ped in atrasados[:10]:
        itens.append({"nivel": "atencao", "titulo": f"Entrega atrasada {ped.codigo}",
                      "detalhe": f"{ped.get_status_display()} · previsão {ped.previsao_entrega:%d/%m}", "produto": None})
    return itens
