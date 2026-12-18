from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Avg, Count, Q, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from assistente.conversa import encerrar_conversa

from . import servicos
from .forms import AvaliacaoForm, CadastroForm, CheckoutForm, EntrarForm, FeedbackForm, RastreioForm
from .models import Avaliacao, Categoria, Feedback, Pedido, Produto


def _anotar(qs):
    return qs.annotate(
        media=Avg("avaliacoes__nota", filter=Q(avaliacoes__aprovada=True)),
        n_aval=Count("avaliacoes", filter=Q(avaliacoes__aprovada=True), distinct=True),
    )


def home(request):
    ativos = Produto.objects.filter(ativo=True).select_related("categoria")
    mais_vendidos = _anotar(ativos).annotate(vendidos=Sum("itens_vendidos__quantidade")).order_by("-vendidos")[:4]
    carrossel = list(_anotar(ativos.filter(destaque=True)).order_by("-preco_venda")[:8])
    if len(carrossel) < 8:
        ids = [p.id for p in carrossel]
        carrossel += list(_anotar(ativos.exclude(id__in=ids)).annotate(vendidos=Sum("itens_vendidos__quantidade"))
                          .order_by("-vendidos")[:8 - len(carrossel)])
    return render(request, "loja/home.html", {
        "carrossel": carrossel,
        "destaques": _anotar(ativos.filter(destaque=True))[:8],
        "mais_vendidos": mais_vendidos,
        "categorias": Categoria.objects.annotate(n=Count("produtos")),
        "depoimentos": Feedback.objects.filter(publico=True, tipo="elogio")[:3],
    })


def catalogo(request, categoria=None):
    qs = _anotar(Produto.objects.filter(ativo=True).select_related("categoria"))
    cat = None
    if categoria:
        cat = get_object_or_404(Categoria, slug=categoria)
        qs = qs.filter(categoria=cat)
    busca = request.GET.get("q", "").strip()
    if busca:
        qs = qs.filter(Q(nome__icontains=busca) | Q(descricao__icontains=busca) | Q(categoria__nome__icontains=busca))
    ordem = request.GET.get("ordem", "relevancia")
    qs = qs.order_by({"menor": "preco_venda", "maior": "-preco_venda", "avaliacao": "-media"}.get(ordem, "-destaque"), "nome")
    pagina = Paginator(qs, 12).get_page(request.GET.get("pagina"))
    return render(request, "loja/catalogo.html", {
        "pagina": pagina, "categoria": cat, "categorias": Categoria.objects.all(), "busca": busca, "ordem": ordem,
    })


def produto(request, slug):
    p = get_object_or_404(Produto.objects.select_related("categoria"), slug=slug, ativo=True)
    form = AvaliacaoForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        aval = form.save(commit=False)
        aval.produto = p
        aval.save()
        messages.success(request, "Obrigado! Sua avaliação foi publicada.")
        return redirect(p.get_absolute_url() + "#avaliacoes")
    avaliacoes = p.avaliacoes.filter(aprovada=True)
    distrib = {n: avaliacoes.filter(nota=n).count() for n in range(5, 0, -1)}
    return render(request, "loja/produto.html", {
        "p": p, "form": form, "avaliacoes": avaliacoes[:20], "resumo": p.resumo_avaliacoes(), "distrib": distrib,
        "relacionados": Produto.objects.filter(categoria=p.categoria, ativo=True).exclude(id=p.id)[:4],
    })


@require_POST
def carrinho_adicionar(request, produto_id):
    p = get_object_or_404(Produto, id=produto_id, ativo=True)
    car = request.session.get("carrinho", {})
    atual = car.get(str(p.id), 0)
    qtd = max(1, int(request.POST.get("quantidade", 1)))
    if p.estoque == 0:
        messages.error(request, f"{p.nome} está esgotado.")
    else:
        car[str(p.id)] = min(atual + qtd, p.estoque)
        request.session["carrinho"] = car
        messages.success(request, f"{p.nome} foi adicionado ao carrinho.")
    return redirect("loja:carrinho")


@require_POST
def carrinho_atualizar(request, produto_id):
    car = request.session.get("carrinho", {})
    qtd = int(request.POST.get("quantidade", 0))
    if qtd <= 0:
        car.pop(str(produto_id), None)
    else:
        car[str(produto_id)] = qtd
    request.session["carrinho"] = car
    return redirect("loja:carrinho")


def carrinho(request):
    itens = servicos.itens_do_carrinho(request.session)
    subtotal = sum(i["total"] for i in itens)
    return render(request, "loja/carrinho.html", {
        "itens": itens, "subtotal": subtotal, "frete_gratis": servicos.FRETE_GRATIS_A_PARTIR,
        "falta_frete": max(servicos.FRETE_GRATIS_A_PARTIR - subtotal, 0),
    })


def checkout(request):
    itens = servicos.itens_do_carrinho(request.session)
    if not itens:
        messages.info(request, "Seu carrinho está vazio.")
        return redirect("loja:catalogo")
    inicial = {"uf": request.session.get("checkout_uf", "RJ")}
    if request.user.is_authenticated:
        inicial.update(cliente_nome=request.user.get_full_name() or request.user.first_name, email=request.user.email)
    form = CheckoutForm(request.POST or None, initial=inicial)
    if request.method == "POST" and form.is_valid():
        try:
            pedido = servicos.criar_pedido(form.cleaned_data, itens)
        except ValueError as e:
            messages.error(request, str(e))
            return redirect("loja:carrinho")
        request.session["carrinho"] = {}
        request.session.pop("checkout_uf", None)
        encerrar_conversa(request.session)  # pedido confirmado: o próximo atendimento começa do zero
        request.session["ultimo_pedido"] = pedido.codigo
        return redirect("loja:pedido_confirmado", codigo=pedido.codigo)
    subtotal = sum(i["total"] for i in itens)
    return render(request, "loja/checkout.html", {
        "form": form, "itens": itens, "subtotal": subtotal,
        "frete": servicos.calcular_frete(form["uf"].value() or inicial["uf"], subtotal),
    })


def pedido_confirmado(request, codigo):
    if request.session.get("ultimo_pedido") != codigo:
        return redirect("loja:rastrear")
    pedido = get_object_or_404(Pedido.objects.prefetch_related("itens__produto"), codigo=codigo)
    return render(request, "loja/pedido_confirmado.html", {"pedido": pedido})


def rastrear(request):
    form = RastreioForm(request.GET or None)
    pedido = None
    if request.GET and form.is_valid():
        pedido = (Pedido.objects.prefetch_related("itens__produto")
                  .filter(codigo__iexact=form.cleaned_data["codigo"], email__iexact=form.cleaned_data["email"]).first())
        if not pedido:
            messages.error(request, "Não encontramos um pedido com esse código e e-mail.")
        else:
            servicos.sincronizar_correios_silencioso(pedido)
    etapas = ["Pagamento confirmado", "Em separação", "Enviado", "Em trânsito", "Entregue"]
    eventos = pedido.eventos_rastreio.all() if pedido else []
    return render(request, "loja/rastrear.html", {"form": form, "pedido": pedido, "etapas": etapas, "eventos": eventos})


def avaliacoes(request):
    form = FeedbackForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Recebemos seu feedback. Obrigado por ajudar a melhorar a loja!")
        return redirect("loja:avaliacoes")
    aval = Avaliacao.objects.filter(aprovada=True).select_related("produto")
    geral = aval.aggregate(media=Avg("nota"), total=Count("id"))
    return render(request, "loja/avaliacoes.html", {
        "form": form,
        "avaliacoes": aval[:12],
        "feedbacks": Feedback.objects.filter(publico=True)[:8],
        "media": round(geral["media"] or 0, 1), "total": geral["total"],
        "distrib": {n: aval.filter(nota=n).count() for n in range(5, 0, -1)},
    })


# ---------- Conta do cliente ----------
class Entrar(auth_views.LoginView):
    template_name = "loja/conta_entrar.html"
    authentication_form = EntrarForm
    redirect_authenticated_user = True
    next_page = "loja:minha_conta"


def cadastrar(request):
    if request.user.is_authenticated:
        return redirect("loja:minha_conta")
    form = CadastroForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user, backend="django.contrib.auth.backends.ModelBackend")
        messages.success(request, f"Conta criada. Bem-vindo(a), {user.first_name}!")
        return redirect(request.GET.get("next") if url_has_allowed_host_and_scheme(
            request.GET.get("next", ""), {request.get_host()}) else "loja:minha_conta")
    return render(request, "loja/conta_cadastrar.html", {"form": form})


@login_required(login_url="loja:entrar")
def minha_conta(request):
    pedidos = (Pedido.objects.filter(email__iexact=request.user.email)
               .prefetch_related("itens__produto").order_by("-criado_em"))
    return render(request, "loja/minha_conta.html", {"pedidos": pedidos})
