"""Cálculos de contabilidade: receita, custos, despesas e lucro ou déficit."""
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Count, DecimalField, ExpressionWrapper, F, Sum
from django.db.models.functions import TruncDate
from django.utils import timezone

from loja.models import Despesa, ItemPedido, Pedido

ZERO = Decimal("0")
DIN = DecimalField(max_digits=14, decimal_places=2)


def _hoje():
    return timezone.localdate()


def resultado_diario(inicio: date, fim: date):
    """Lista de dicts por dia: receita, cmv, frete_custo, despesas, lucro e acumulado."""
    validos = Pedido.objects.exclude(status="cancelado")
    itens = (ItemPedido.objects.filter(pedido__in=validos)
             .annotate(dia=TruncDate("pedido__criado_em"))
             .filter(dia__range=(inicio, fim))
             .values("dia")
             .annotate(
                 venda=Sum(ExpressionWrapper(F("preco_unitario") * F("quantidade"), output_field=DIN)),
                 custo=Sum(ExpressionWrapper(F("custo_unitario") * F("quantidade"), output_field=DIN)),
                 unidades=Sum("quantidade")))
    fretes = (validos.annotate(dia=TruncDate("criado_em")).filter(dia__range=(inicio, fim))
              .values("dia").annotate(cobrado=Sum("frete"), custo=Sum("custo_frete"), pedidos=Count("id")))
    desp = Despesa.objects.filter(data__range=(inicio, fim)).values("data").annotate(v=Sum("valor"))

    por_dia = defaultdict(lambda: defaultdict(lambda: ZERO))
    for r in itens:
        d = por_dia[r["dia"]]
        d["vendas"] += r["venda"]; d["cmv"] += r["custo"]; d["unidades"] += r["unidades"]
    for r in fretes:
        d = por_dia[r["dia"]]
        d["frete"] += r["cobrado"]; d["frete_custo"] += r["custo"]; d["pedidos"] += r["pedidos"]
    for r in desp:
        por_dia[r["data"]]["despesas"] += r["v"]

    linhas, acumulado, dia = [], ZERO, inicio
    while dia <= fim:
        d = por_dia[dia]
        receita = d["vendas"] + d["frete"]
        lucro = receita - d["cmv"] - d["frete_custo"] - d["despesas"]
        acumulado += lucro
        linhas.append({
            "data": dia, "pedidos": int(d["pedidos"]), "unidades": int(d["unidades"]),
            "receita": receita, "cmv": d["cmv"], "frete_custo": d["frete_custo"],
            "despesas": d["despesas"], "lucro": lucro, "acumulado": acumulado,
        })
        dia += timedelta(days=1)
    return linhas


def agrupar_mensal(linhas):
    meses = {}
    for l in linhas:
        m = meses.setdefault(l["data"].strftime("%Y-%m"), defaultdict(lambda: ZERO))
        for k in ("pedidos", "unidades", "receita", "cmv", "frete_custo", "despesas", "lucro"):
            m[k] += l[k]
    return [{"mes": k, **v} for k, v in sorted(meses.items())]


def resumo(dias=30):
    fim = _hoje()
    atual = resultado_diario(fim - timedelta(days=dias - 1), fim)
    anterior = resultado_diario(fim - timedelta(days=2 * dias - 1), fim - timedelta(days=dias))

    def tot(ls):
        t = defaultdict(lambda: ZERO)
        for l in ls:
            for k in ("pedidos", "unidades", "receita", "cmv", "frete_custo", "despesas", "lucro"):
                t[k] += l[k]
        t["margem"] = (t["lucro"] / t["receita"] * 100) if t["receita"] else ZERO
        t["ticket"] = (t["receita"] / t["pedidos"]) if t["pedidos"] else ZERO
        return t

    a, b = tot(atual), tot(anterior)

    def var(k):
        return float((a[k] - b[k]) / abs(b[k]) * 100) if b[k] else None

    return {"linhas": atual, "total": a, "anterior": b,
            "var": {k: var(k) for k in ("receita", "lucro", "pedidos", "ticket")}}


def vendas_por_categoria(dias=30):
    inicio = _hoje() - timedelta(days=dias - 1)
    return list(ItemPedido.objects.exclude(pedido__status="cancelado")
                .filter(pedido__criado_em__date__gte=inicio)
                .values("produto__categoria__nome")
                .annotate(receita=Sum(ExpressionWrapper(F("preco_unitario") * F("quantidade"), output_field=DIN)),
                          lucro=Sum(ExpressionWrapper((F("preco_unitario") - F("custo_unitario")) * F("quantidade"), output_field=DIN)))
                .order_by("-receita"))


def despesas_por_categoria(dias=30):
    inicio = _hoje() - timedelta(days=dias - 1)
    nomes = dict(Despesa.CATEGORIAS)
    return [{"categoria": nomes[r["categoria"]], "valor": r["v"]}
            for r in Despesa.objects.filter(data__gte=inicio).values("categoria").annotate(v=Sum("valor")).order_by("-v")]
