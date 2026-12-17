"""Regras de negócio da loja: carrinho, pedidos e estoque."""
import logging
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


# ---------- Correios ----------

ORDEM_STATUS = ["pago", "separacao", "enviado", "transito", "entregue"]


def usa_correios(pedido):
    from . import correios
    return (correios.ativo() and pedido.status not in ("cancelado", "entregue")
            and "correios" in (pedido.transportadora or "").lower()
            and correios.codigo_valido(pedido.codigo_rastreio))


def sincronizar_correios(pedido, forcar=False):
    """Busca os eventos nos Correios, grava os novos e avança o status do pedido.

    Nunca volta o status para trás nem mexe em pedido cancelado. Devolve a
    quantidade de eventos novos. Levanta correios.CorreiosErro se a API falhar.
    """
    from django.conf import settings

    from . import correios
    from .models import EventoRastreio

    if not usa_correios(pedido):
        return 0
    agora = timezone.now()
    if (not forcar and pedido.rastreio_consultado_em
            and agora - pedido.rastreio_consultado_em < timedelta(minutes=settings.CORREIOS_INTERVALO_MIN)):
        return 0
    eventos = correios.rastrear(pedido.codigo_rastreio)
    novos = 0
    for e in eventos:
        _, criado = EventoRastreio.objects.get_or_create(
            pedido=pedido, codigo=e.codigo, tipo=e.tipo, data_hora=e.data_hora,
            defaults={"descricao": e.descricao[:200], "detalhe": e.detalhe[:200], "local": e.local[:120]},
        )
        novos += criado

    novo_status = pedido.status
    if any(e.entregue for e in eventos):
        novo_status = "entregue"
    elif any(e.codigo not in correios.POSTADO for e in eventos):
        novo_status = "transito"
    elif eventos:
        novo_status = "enviado"
    campos = ["rastreio_consultado_em"]
    pedido.rastreio_consultado_em = agora
    if ORDEM_STATUS.index(novo_status) > ORDEM_STATUS.index(pedido.status):
        pedido.status = novo_status
        campos.append("status")
        if novo_status == "entregue":
            entrega = next(e for e in reversed(eventos) if e.entregue)
            pedido.entregue_em = timezone.localdate(entrega.data_hora)
            campos.append("entregue_em")
    pedido.save(update_fields=campos)
    return novos


def sincronizar_correios_silencioso(pedido):
    """Para as páginas do cliente: se os Correios falharem, mostra o que já temos."""
    from . import correios
    try:
        sincronizar_correios(pedido)
    except correios.CorreiosErro as e:
        logging.getLogger("loja.correios").warning("Rastreio %s: %s", pedido.codigo, e)
