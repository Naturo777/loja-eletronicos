"""Planilha de estoque, vendas e resultado (lucro ou déficit), gerada todo dia a partir do banco."""
import shutil
from datetime import timedelta

from django.conf import settings
from django.db.models import Sum
from django.utils import timezone
from openpyxl import Workbook
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from loja.models import Despesa, ItemPedido, Produto

from . import financeiro
from .mercadoria import vendidos_por_produto

ROXO = "5B21B6"
BRL = '"R$" #,##0.00;[Red]-"R$" #,##0.00'
PCT = '0.0"%"'
CAB = Font(bold=True, color="FFFFFF")
FUNDO_CAB = PatternFill("solid", fgColor=ROXO)
VERMELHO = PatternFill("solid", fgColor="FDE2E2")
AMARELO = PatternFill("solid", fgColor="FEF3C7")
VERDE = PatternFill("solid", fgColor="DCFCE7")


def _tabela(ws, cabecalho, linhas, formatos=None, larguras=None):
    ws.append(cabecalho)
    for c in ws[ws.max_row]:
        c.font, c.fill, c.alignment = CAB, FUNDO_CAB, Alignment(horizontal="center", vertical="center", wrap_text=True)
    inicio = ws.max_row + 1
    for l in linhas:
        ws.append(l)
    for col, fmt in (formatos or {}).items():
        for (cel,) in ws.iter_rows(min_row=inicio, min_col=col, max_col=col):
            cel.number_format = fmt
    for i, w in enumerate(larguras or [], start=1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.freeze_panes = ws.cell(row=inicio, column=1)
    ws.auto_filter.ref = f"A{inicio - 1}:{get_column_letter(len(cabecalho))}{max(ws.max_row, inicio)}"
    return inicio


def gerar(destino_dir=None):
    destino_dir = destino_dir or settings.RELATORIOS_DIR
    destino_dir.mkdir(parents=True, exist_ok=True)
    hoje = timezone.localdate()
    wb = Workbook()

    # ---- Estoque ----
    ws = wb.active
    ws.title = "Estoque"
    v30 = vendidos_por_produto(30)
    linhas = []
    for p in Produto.objects.select_related("categoria").order_by("categoria__nome", "nome"):
        giro = v30.get(p.id, 0) / 30
        linhas.append([p.sku, p.nome, p.categoria.nome, float(p.preco_custo), float(p.preco_venda), float(p.margem),
                       p.estoque, p.estoque_minimo, {"ok": "OK", "baixo": "Abaixo do mínimo", "esgotado": "Esgotado"}[p.situacao_estoque],
                       float(p.preco_custo * p.estoque), v30.get(p.id, 0), round(p.estoque / giro) if giro else None])
    ini = _tabela(ws, ["SKU", "Produto", "Categoria", "Custo unit.", "Preço venda", "Margem", "Estoque", "Mínimo",
                       "Situação", "Valor em estoque (custo)", "Vendidos 30 dias", "Cobertura (dias)"],
                  linhas, {4: BRL, 5: BRL, 6: PCT, 10: BRL}, [10, 34, 14, 12, 12, 9, 9, 9, 17, 16, 11, 11])
    fim = ws.max_row
    ws.conditional_formatting.add(f"I{ini}:I{fim}", CellIsRule(operator="equal", formula=['"Esgotado"'], fill=VERMELHO))
    ws.conditional_formatting.add(f"I{ini}:I{fim}", CellIsRule(operator="equal", formula=['"Abaixo do mínimo"'], fill=AMARELO))
    ws.append([])
    ws.append(["", "Total em estoque", "", "", "", "", f"=SUM(G{ini}:G{fim})", "", "", f"=SUM(J{ini}:J{fim})"])
    ws.cell(ws.max_row, 10).number_format = BRL
    for c in ws[ws.max_row]:
        c.font = Font(bold=True)

    # ---- Resultado diário (lucros e déficits) ----
    ws = wb.create_sheet("Resultado diário")
    linhas_dia = financeiro.resultado_diario(hoje - timedelta(days=179), hoje)
    ini = _tabela(ws, ["Data", "Pedidos", "Receita", "Custo das mercadorias", "Custo de frete", "Despesas",
                       "Lucro / déficit", "Acumulado", "Situação"],
                  [[l["data"], l["pedidos"], float(l["receita"]), float(l["cmv"]), float(l["frete_custo"]),
                    float(l["despesas"]), float(l["lucro"]), float(l["acumulado"]),
                    "Lucro" if l["lucro"] > 0 else ("Déficit" if l["lucro"] < 0 else "Zero")] for l in reversed(linhas_dia)],
                  {1: "DD/MM/YYYY", 3: BRL, 4: BRL, 5: BRL, 6: BRL, 7: BRL, 8: BRL}, [12, 9, 14, 14, 13, 13, 15, 15, 10])
    fim = ws.max_row
    ws.conditional_formatting.add(f"I{ini}:I{fim}", CellIsRule(operator="equal", formula=['"Déficit"'], fill=VERMELHO))
    ws.conditional_formatting.add(f"I{ini}:I{fim}", CellIsRule(operator="equal", formula=['"Lucro"'], fill=VERDE))

    # ---- Resultado mensal ----
    ws = wb.create_sheet("Resultado mensal")
    ini = _tabela(ws, ["Mês", "Pedidos", "Unidades", "Receita", "Custo das mercadorias", "Custo de frete",
                       "Despesas", "Lucro / déficit", "Margem líquida"],
                  [[m["mes"], int(m["pedidos"]), int(m["unidades"]), float(m["receita"]), float(m["cmv"]),
                    float(m["frete_custo"]), float(m["despesas"]), float(m["lucro"]),
                    float(m["lucro"] / m["receita"] * 100) if m["receita"] else 0] for m in financeiro.agrupar_mensal(linhas_dia)],
                  {4: BRL, 5: BRL, 6: BRL, 7: BRL, 8: BRL, 9: PCT}, [10, 9, 10, 14, 14, 13, 13, 15, 12])
    fim = ws.max_row
    ws.conditional_formatting.add(f"H{ini}:H{fim}", CellIsRule(operator="lessThan", formula=["0"], fill=VERMELHO))

    # ---- Histórico de vendas ----
    ws = wb.create_sheet("Histórico de vendas")
    itens = (ItemPedido.objects.select_related("pedido", "produto__categoria")
             .order_by("-pedido__criado_em", "pedido__codigo"))
    _tabela(ws, ["Data", "Pedido", "Canal", "Status", "Cidade", "UF", "Produto", "Categoria", "Qtd.",
                 "Preço unit.", "Custo unit.", "Receita", "Lucro bruto"],
            [[timezone.localtime(i.pedido.criado_em).replace(tzinfo=None), i.pedido.codigo, i.pedido.get_canal_display(),
              i.pedido.get_status_display(), i.pedido.cidade, i.pedido.uf, i.produto.nome, i.produto.categoria.nome,
              i.quantidade, float(i.preco_unitario), float(i.custo_unitario), float(i.total),
              float((i.preco_unitario - i.custo_unitario) * i.quantidade)] for i in itens],
            {1: "DD/MM/YYYY HH:MM", 10: BRL, 11: BRL, 12: BRL, 13: BRL}, [16, 12, 10, 18, 16, 5, 34, 14, 6, 12, 12, 12, 12])

    # ---- Despesas ----
    ws = wb.create_sheet("Despesas")
    _tabela(ws, ["Data", "Descrição", "Categoria", "Valor"],
            [[d.data, d.descricao, d.get_categoria_display(), float(d.valor)] for d in Despesa.objects.all()],
            {1: "DD/MM/YYYY", 4: BRL}, [12, 36, 20, 14])

    # ---- Resumo (primeira aba) ----
    ws = wb.create_sheet("Resumo", 0)
    r = financeiro.resumo(30)
    t = r["total"]
    valor_estoque = sum(float(p.preco_custo * p.estoque) for p in Produto.objects.all())
    ws["A1"] = "Nexo Eletrônicos · Estoque, vendas e resultado"
    ws["A1"].font = Font(bold=True, size=14, color=ROXO)
    ws["A2"] = f"Atualizada em {timezone.localtime():%d/%m/%Y %H:%M} · indicadores dos últimos 30 dias"
    ws["A2"].font = Font(italic=True, color="666666")
    dados = [
        ("Receita", float(t["receita"]), BRL), ("Custo das mercadorias", float(t["cmv"]), BRL),
        ("Custo de frete", float(t["frete_custo"]), BRL), ("Despesas", float(t["despesas"]), BRL),
        ("Lucro / déficit", float(t["lucro"]), BRL), ("Margem líquida", float(t["margem"]), PCT),
        ("Pedidos", int(t["pedidos"]), "0"), ("Ticket médio", float(t["ticket"]), BRL),
        ("Valor em estoque (custo)", valor_estoque, BRL),
        ("Produtos abaixo do mínimo ou esgotados", sum(1 for p in Produto.objects.all() if p.situacao_estoque != "ok"), "0"),
    ]
    for i, (rot, val, fmt) in enumerate(dados, start=4):
        ws.cell(i, 1, rot).font = Font(bold=True)
        c = ws.cell(i, 2, val)
        c.number_format = fmt
    ws["B8"].fill = VERDE if t["lucro"] >= 0 else VERMELHO
    ws.column_dimensions["A"].width = 40
    ws.column_dimensions["B"].width = 18

    nome = destino_dir / f"planilha-{hoje:%Y-%m-%d}.xlsx"
    wb.save(nome)
    shutil.copyfile(nome, destino_dir / "planilha-atual.xlsx")
    return nome


def garantir_do_dia():
    """Gera a planilha do dia se ainda não existir (chamado pelo painel e pelo comando diário)."""
    arq = settings.RELATORIOS_DIR / f"planilha-{timezone.localdate():%Y-%m-%d}.xlsx"
    return arq if arq.exists() else gerar()
