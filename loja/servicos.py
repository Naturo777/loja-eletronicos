"""Regras de negócio da loja: carrinho, pedidos e estoque."""
import random
import string
from datetime import timedelta
from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from .models import ItemPedido, MovimentoEstoque, Pedido, Produto

FRETE_GRATIS_A_PARTIR = Decimal("499.00")
FRETE_POR_UF = {"RJ": Decimal("19.90"), "SP": Decimal("24.90"), "MG": Decimal("24.90"), "ES": Decimal("24.90")}
FRETE_PADRAO = Decimal("39.90")


def calcular_frete(uf, subtotal):
    if subtotal >= FRETE_GRATIS_A_PARTIR:
        return Decimal("0.00")
    return FRETE_POR_UF.get(uf.upper(), FRETE_PADRAO)


def itens_do_carrinho(session):
    dados = session.get("carrinho", {})
    produtos = Produto.objects.in_bulk([int(i) for i in dados])
    itens = []
    for pid, qtd in dados.items():
        p = produtos.get(int(pid))
        if p and p.ativo:
            qtd = min(qtd, p.estoque) if p.estoque else 0
            itens.append({"produto": p, "quantidade": qtd, "total": p.preco_venda * qtd})
    return [i for i in itens if i["quantidade"] > 0]


def novo_codigo():
    while True:
        codigo = "PED-" + "".join(random.choices(string.ascii_uppercase + string.digits, k=6))
        if not Pedido.objects.filter(codigo=codigo).exists():
            return codigo


def registrar_movimento(produto, tipo, quantidade, motivo, quando=None):
    if tipo == MovimentoEstoque.SAIDA:
        produto.estoque -= quantidade
    else:
        produto.estoque += quantidade
    produto.save(update_fields=["estoque"])
    MovimentoEstoque.objects.create(
        produto=produto, tipo=tipo, quantidade=quantidade, saldo_apos=produto.estoque,
        motivo=motivo, criado_em=quando or timezone.now(),
    )


@transaction.atomic
def criar_pedido(dados_cliente, itens, canal="site", quando=None):
    """Cria o pedido, baixa o estoque e registra as saídas. Levanta ValueError sem estoque."""
    quando = quando or timezone.now()
    ids = [i["produto"].id for i in itens]
    produtos = {p.id: p for p in Produto.objects.select_for_update().filter(id__in=ids)}
    for i in itens:
        if produtos[i["produto"].id].estoque < i["quantidade"]:
            raise ValueError(f"Estoque insuficiente para {i['produto'].nome}.")
    subtotal = sum((produtos[i["produto"].id].preco_venda * i["quantidade"] for i in itens), Decimal("0"))
    frete = calcular_frete(dados_cliente["uf"], subtotal)
    pedido = Pedido.objects.create(
        codigo=novo_codigo(), frete=frete, custo_frete=(frete or Decimal("22.00")) * Decimal("0.85"),
        canal=canal, criado_em=quando, previsao_entrega=(quando + timedelta(days=7)).date(),
        **dados_cliente,
    )
    for i in itens:
        p = produtos[i["produto"].id]
        ItemPedido.objects.create(
            pedido=pedido, produto=p, quantidade=i["quantidade"],
            preco_unitario=p.preco_venda, custo_unitario=p.preco_custo,
        )
        registrar_movimento(p, MovimentoEstoque.SAIDA, i["quantidade"], f"Venda {pedido.codigo}", quando)
    return pedido
