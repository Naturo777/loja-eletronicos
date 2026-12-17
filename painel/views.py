"""Painel do administrador: contabilidade, mercadoria, entregas, avaliações e atendimento.

Tudo aqui exige login de um usuário da equipe (is_staff); a planilha só é entregue por estas views.
"""
from datetime import timedelta
from functools import wraps

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import user_passes_test
from django.db.models import Count, F, Q
from django.http import FileResponse, Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from assistente.models import MensagemAtendimento
from assistente.views import atender
from loja.models import Avaliacao, Feedback, MovimentoEstoque, Pedido, Produto
from loja import correios, servicos
from loja.servicos import registrar_movimento

from . import financeiro, mercadoria, planilha


def admin_required(view):
    protegido = user_passes_test(lambda u: u.is_active and u.is_staff, login_url="painel:entrar")(view)

    @wraps(view)
    def interno(request, *a, **kw):
        return protegido(request, *a, **kw)
    return interno


class Entrar(auth_views.LoginView):
    template_name = "painel/entrar.html"

    def dispatch(self, request, *args, **kwargs):
        # Só a equipe é levada direto ao painel; um cliente logado vê o formulário (evita laço de redirecionamento)
        if request.user.is_authenticated and request.user.is_staff:
            return redirect(self.get_success_url())
        return super().dispatch(request, *args, **kwargs)

    def get_success_url(self):
        return self.get_redirect_url() or reverse_lazy("painel:visao_geral")


def _f(v):
    return round(float(v), 2)


@admin_required
def visao_geral(request):
    dias = int(request.GET.get("dias", 30)) if request.GET.get("dias") in ("7", "30", "90") else 30
    r = financeiro.resumo(dias)
    hoje = timezone.localdate()
    seis_meses = financeiro.agrupar_mensal(financeiro.resultado_diario((hoje - timedelta(days=180)).replace(day=1), hoje))
    status = dict(Pedido.objects.filter(criado_em__date__gte=hoje - timedelta(days=dias - 1))
                  .values_list("status").annotate(n=Count("id")))
    dados = {
        "dias": [l["data"].strftime("%d/%m") for l in r["linhas"]],
        "receita": [_f(l["receita"]) for l in r["linhas"]],
        "custos": [_f(l["cmv"] + l["frete_custo"] + l["despesas"]) for l in r["linhas"]],
        "lucro": [_f(l["lucro"]) for l in r["linhas"]],
        "meses": [m["mes"] for m in seis_meses],
        "lucro_mes": [_f(m["lucro"]) for m in seis_meses],
        "cat_nomes": [c["produto__categoria__nome"] for c in financeiro.vendas_por_categoria(dias)],
        "cat_receita": [_f(c["receita"]) for c in financeiro.vendas_por_categoria(dias)],
        "desp_nomes": [d["categoria"] for d in financeiro.despesas_por_categoria(dias)],
        "desp_valor": [_f(d["valor"]) for d in financeiro.despesas_por_categoria(dias)],
    }
    return render(request, "painel/visao_geral.html", {
        "r": r, "dias": dias, "dados": dados, "seis_meses": list(reversed(seis_meses)),
        "status": [(rot, status.get(cod, 0)) for cod, rot in Pedido.STATUS],
        "alertas": mercadoria.alertas()[:6], "secao": "visao",
    })


@admin_required
def mercadoria_view(request, produto_id=None):
    produtos = Produto.objects.filter(ativo=True).select_related("categoria")
    if produto_id is None:
        mais = mercadoria.vendidos_por_produto(30)
        produto_id = max(mais, key=mais.get) if mais else produtos.first().id
    p = get_object_or_404(produtos, id=produto_id)
    grupos = mercadoria.lista_acompanhamento()
    mais30 = mercadoria.vendidos_por_produto(30)
    abas = sorted(produtos, key=lambda x: -mais30.get(x.id, 0))[:5]
    if p not in abas:
        abas = abas[:4] + [p]
    historico = MovimentoEstoque.objects.select_related("produto").order_by("-criado_em", "-id")[:12]
    return render(request, "painel/mercadoria.html", {
        "p": p, "grupos": grupos, "abas": abas, "alertas": mercadoria.alertas(), "historico": historico,
        "vendidos30": mais30.get(p.id, 0), "secao": "mercadoria",
        "valor_estoque": p.preco_custo * p.estoque,
        "planilha_ok": (settings.RELATORIOS_DIR / "planilha-atual.xlsx").exists(),
    })


@admin_required
def api_velas(request, produto_id):
    p = get_object_or_404(Produto, id=produto_id)
    dias = min(max(int(request.GET.get("dias", 90)), 7), 180)
    return JsonResponse({"produto": p.nome, "minimo": p.estoque_minimo, "velas": mercadoria.velas_estoque(p, dias)})


@admin_required
@require_POST
def repor_estoque(request, produto_id):
    p = get_object_or_404(Produto, id=produto_id)
    try:
        qtd = int(request.POST.get("quantidade", 0))
    except ValueError:
        qtd = 0
    tipo = request.POST.get("tipo", "entrada")
    if qtd <= 0 or (tipo == "saida" and qtd > p.estoque):
        messages.error(request, "Quantidade inválida.")
    else:
        motivo = "Reposição manual" if tipo == "entrada" else "Ajuste de inventário"
        registrar_movimento(p, MovimentoEstoque.ENTRADA if tipo == "entrada" else MovimentoEstoque.SAIDA, qtd, motivo)
        messages.success(request, f"{p.nome}: estoque agora em {p.estoque} unidades.")
    return redirect("painel:mercadoria_produto", produto_id=p.id)


@admin_required
def entregas(request):
    qs = Pedido.objects.prefetch_related("itens__produto")
    status = request.GET.get("status", "")
    busca = request.GET.get("q", "").strip()
    hoje = timezone.localdate()
    if status == "atrasados":
        qs = qs.exclude(status__in=["entregue", "cancelado"]).filter(previsao_entrega__lt=hoje)
    elif status:
        qs = qs.filter(status=status)
    if busca:
        qs = qs.filter(Q(codigo__icontains=busca) | Q(cliente_nome__icontains=busca) | Q(cidade__icontains=busca))
    abertos = Pedido.objects.exclude(status__in=["entregue", "cancelado"])
    entregues30 = Pedido.objects.filter(status="entregue", entregue_em__gte=hoje - timedelta(days=30))
    no_prazo = entregues30.filter(entregue_em__lte=F("previsao_entrega")).count()
    return render(request, "painel/entregas.html", {
        "pedidos": qs[:60], "status": status, "busca": busca, "hoje": hoje, "secao": "entregas",
        "contagem": [(cod, rot, abertos.filter(status=cod).count()) for cod, rot in Pedido.STATUS[:4]],
        "atrasados": abertos.filter(previsao_entrega__lt=hoje).count(),
        "pontualidade": round(no_prazo / entregues30.count() * 100) if entregues30.count() else None,
        "STATUS": Pedido.STATUS, "correios_ativo": correios.ativo(),
    })


@admin_required
@require_POST
def atualizar_entrega(request, pedido_id):
    ped = get_object_or_404(Pedido, id=pedido_id)
    novo = request.POST.get("status")
    if novo in dict(Pedido.STATUS):
        ped.status = novo
        ped.codigo_rastreio = request.POST.get("codigo_rastreio", ped.codigo_rastreio).strip()
        ped.transportadora = request.POST.get("transportadora", ped.transportadora).strip()
        if not ped.transportadora and correios.codigo_valido(ped.codigo_rastreio):
            ped.transportadora = "Correios"  # código válido dos Correios
        ped.entregue_em = timezone.localdate() if novo == "entregue" and not ped.entregue_em else ped.entregue_em
        ped.save()
        messages.success(request, f"Pedido {ped.codigo} atualizado para {ped.get_status_display()}.")
        _consultar_correios(request, ped)
    voltar = request.POST.get("voltar", "")
    if url_has_allowed_host_and_scheme(voltar, allowed_hosts={request.get_host()}):
        return redirect(voltar)
    return redirect("painel:entregas")


def _consultar_correios(request, ped):
    if not servicos.usa_correios(ped):
        return
    try:
        novos = servicos.sincronizar_correios(ped, forcar=True)
    except correios.CorreiosErro as e:
        messages.error(request, f"Correios ({ped.codigo_rastreio}): {e}")
        return
    ped.refresh_from_db()
    messages.success(request, f"Correios: {novos} evento(s) novo(s) para {ped.codigo}, agora {ped.get_status_display()}.")


@admin_required
@require_POST
def consultar_correios(request, pedido_id):
    ped = get_object_or_404(Pedido, id=pedido_id)
    if not correios.ativo():
        messages.error(request, "Correios não configurados: preencha as credenciais CORREIOS_* no .env.")
    elif not servicos.usa_correios(ped):
        messages.error(request, f"{ped.codigo}: precisa ser Correios, com código válido dos Correios e ainda não entregue.")
    else:
        _consultar_correios(request, ped)
    voltar = request.POST.get("voltar", "")
    if url_has_allowed_host_and_scheme(voltar, allowed_hosts={request.get_host()}):
        return redirect(voltar)
    return redirect("painel:entregas")


@admin_required
def avaliacoes(request):
    return render(request, "painel/avaliacoes.html", {
        "avaliacoes": Avaliacao.objects.select_related("produto")[:40],
        "feedbacks": Feedback.objects.all()[:40], "secao": "avaliacoes",
    })


@admin_required
@require_POST
def moderar_avaliacao(request, avaliacao_id):
    a = get_object_or_404(Avaliacao, id=avaliacao_id)
    a.aprovada = not a.aprovada
    a.save(update_fields=["aprovada"])
    return redirect("painel:avaliacoes")


@admin_required
@require_POST
def responder_feedback(request, feedback_id):
    f = get_object_or_404(Feedback, id=feedback_id)
    f.resposta = request.POST.get("resposta", "").strip()
    f.publico = request.POST.get("publico") == "on"
    f.save(update_fields=["resposta", "publico"])
    messages.success(request, "Resposta salva.")
    return redirect("painel:avaliacoes")


@admin_required
def atendimento(request):
    if request.method == "POST":  # simulador: mensagem como se viesse do WhatsApp
        texto = request.POST.get("texto", "").strip()
        if texto:
            atender("whatsapp", request.POST.get("numero", "5521900000000"), texto[:1000])
        return redirect("painel:atendimento")
    contatos = (MensagemAtendimento.objects.values("canal", "contato")
                .annotate(n=Count("id")).order_by("-n")[:20])
    return render(request, "painel/atendimento.html", {
        "mensagens": MensagemAtendimento.objects.order_by("-criado_em", "-id")[:40][::-1],
        "contatos": contatos, "secao": "atendimento",
        "ia_ativa": settings.ASSISTENTE_IA,
        "whatsapp_ativo": bool(settings.WHATSAPP_TOKEN),
    })


@admin_required
def baixar_planilha(request):
    if request.GET.get("gerar"):
        planilha.gerar()
    else:
        planilha.garantir_do_dia()
    arq = settings.RELATORIOS_DIR / "planilha-atual.xlsx"
    if not arq.exists():
        raise Http404
    nome = f"nexo-estoque-vendas-{timezone.localdate():%Y-%m-%d}.xlsx"
    return FileResponse(arq.open("rb"), as_attachment=True, filename=nome)
