import json

from django.conf import settings
from django.contrib import messages
from django.http import HttpResponse, HttpResponseForbidden, JsonResponse
from django.shortcuts import render
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods, require_POST

from loja import servicos
from loja.forms import UFS, RastreioForm
from loja.models import Categoria, Pedido, Produto

from . import whatsapp
from .conversa import conversa_atual, encerrar_conversa
from .models import MensagemAtendimento
from .responder import responder


def _historico(canal, contato):
    msgs = MensagemAtendimento.objects.filter(canal=canal, contato=contato).order_by("-criado_em", "-id")[:8]
    return [{"papel": m.papel, "texto": m.texto} for m in reversed(msgs)]


def atender(canal, contato, texto):
    historico = _historico(canal, contato)
    MensagemAtendimento.objects.create(canal=canal, contato=contato, papel="cliente", texto=texto)
    resposta, modo = responder(texto, historico)
    msg = MensagemAtendimento.objects.create(canal=canal, contato=contato, papel="assistente", texto=resposta, modo=modo)
    return resposta, modo, msg


@require_POST
def chat(request):
    try:
        texto = json.loads(request.body or b"{}").get("mensagem", "")
    except json.JSONDecodeError:
        return JsonResponse({"erro": "JSON inválido"}, status=400)
    cid = conversa_atual(request.session)
    # Grava já: se o cliente trocar de página enquanto a Lumi responde, a próxima página encontra a conversa
    request.session.save()
    resposta, modo, _ = atender("site", cid, str(texto)[:1000])
    return JsonResponse({"resposta": resposta, "modo": modo})


@require_http_methods(["GET", "POST"])
def historico(request):
    """Mensagens da conversa em andamento, para o chat continuar de onde parou em qualquer página.

    POST abre a conversa antes da primeira mensagem: assim o cookie de sessão chega ao navegador
    mesmo que o cliente troque de página enquanto a Lumi ainda responde.
    """
    cid = conversa_atual(request.session, criar=request.method == "POST")
    if not cid:
        return JsonResponse({"mensagens": []})
    msgs = MensagemAtendimento.objects.filter(canal="site", contato=cid).order_by("-criado_em", "-id")[:60]
    return JsonResponse({"mensagens": [{"papel": m.papel, "texto": m.texto} for m in reversed(msgs)]})


@require_POST
def reiniciar(request):
    encerrar_conversa(request.session)
    return JsonResponse({"ok": True})


@csrf_exempt
@require_http_methods(["GET", "POST"])
def whatsapp_webhook(request):
    if request.method == "GET":  # verificação do webhook pela Meta
        if (request.GET.get("hub.mode") == "subscribe" and settings.WHATSAPP_VERIFY_TOKEN
                and request.GET.get("hub.verify_token") == settings.WHATSAPP_VERIFY_TOKEN):
            return HttpResponse(request.GET.get("hub.challenge", ""))
        return HttpResponseForbidden("token inválido")
    if not whatsapp.assinatura_valida(request.body, request.headers.get("X-Hub-Signature-256")):
        return HttpResponseForbidden("assinatura inválida")
    try:
        payload = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return HttpResponse(status=400)
    for numero, texto in whatsapp.extrair_mensagens(payload):
        resposta, _, msg = atender("whatsapp", numero, texto[:1000])
        msg.enviado = whatsapp.enviar_texto(numero, resposta)
        msg.save(update_fields=["enviado"])
    return HttpResponse("ok")  # a Meta exige 200 rápido


# ---------- Oficina da Lumi ----------
# A oficina é a versão "de cenário" do atendimento: a Lumi monta o pedido com o cliente,
# projeta a revisão na tela holográfica e, ao confirmar, deixa o carrinho pronto para o checkout.

def _catalogo_oficina():
    categorias = []
    for c in Categoria.objects.order_by("nome"):
        produtos = [
            {
                "id": p.id, "nome": p.nome, "preco": float(p.preco_venda), "estoque": p.estoque,
                "imagem": p.imagem_url, "url": p.get_absolute_url(),
            }
            for p in c.produtos.filter(ativo=True).order_by("-destaque", "preco_venda")
        ]
        if produtos:
            categorias.append({"nome": c.nome, "slug": c.slug, "produtos": produtos})
    return categorias


def oficina(request):
    return render(request, "assistente/oficina.html", {
        "dados_oficina": {
            "categorias": _catalogo_oficina(),
            "frete": {
                "gratisAPartir": float(servicos.FRETE_GRATIS_A_PARTIR),
                "porUf": {uf: float(v) for uf, v in servicos.FRETE_POR_UF.items()},
                "padrao": float(servicos.FRETE_PADRAO),
            },
            "urls": {
                "mensagem": reverse("assistente:chat"),
                "carrinho": reverse("assistente:oficina_carrinho"),
                "rastreio": reverse("assistente:oficina_rastreio"),
            },
        },
    })


@require_POST
def oficina_carrinho(request):
    """Recebe o pedido montado com a Lumi e o coloca no carrinho da sessão (substitui o anterior)."""
    try:
        corpo = json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return JsonResponse({"erro": "JSON inválido"}, status=400)
    itens = corpo.get("itens", []) if isinstance(corpo, dict) else []
    if not isinstance(itens, list) or not itens:
        return JsonResponse({"erro": "O pedido está vazio."}, status=400)
    pedidos = {}
    for item in itens[:30]:
        try:
            pid, qtd = int(item.get("id")), int(item.get("quantidade", 1))
        except (TypeError, ValueError, AttributeError):
            return JsonResponse({"erro": "Item inválido."}, status=400)
        if qtd > 0:
            pedidos[pid] = pedidos.get(pid, 0) + qtd
    produtos = Produto.objects.in_bulk(list(pedidos))
    carrinho, faltou = {}, []
    for pid, qtd in pedidos.items():
        p = produtos.get(pid)
        if not p or not p.ativo or p.estoque == 0:
            faltou.append(p.nome if p else str(pid))
            continue
        if qtd > p.estoque:
            faltou.append(p.nome)
        carrinho[str(pid)] = min(qtd, p.estoque)
    if not carrinho:
        return JsonResponse({"erro": "Os produtos escolhidos acabaram de esgotar.", "faltou": faltou}, status=409)
    request.session["carrinho"] = carrinho
    uf = str(corpo.get("uf", "")).upper()[:2]
    if uf in UFS:  # a entrega foi combinada com a Lumi depois da confirmação
        request.session["checkout_uf"] = uf
    return JsonResponse({"checkout": reverse("loja:checkout"), "faltou": faltou})


ETAPAS_RASTREIO = [
    ("Pedido aprovado", "O pagamento foi confirmado e o pedido entrou na oficina."),
    ("Separado na bancada", "Os produtos foram conferidos, testados e embalados."),
    ("Saiu na van da Nexo", "O pacote deixou a oficina."),
    ("Em trânsito", "A caminho da sua cidade."),
    ("Entregue", "O pacote chegou ao endereço."),
]


def oficina_rastreio(request):
    form = RastreioForm(request.GET or None)
    pedido = None
    if request.GET and form.is_valid():
        pedido = (Pedido.objects.prefetch_related("itens__produto")
                  .filter(codigo__iexact=form.cleaned_data["codigo"], email__iexact=form.cleaned_data["email"]).first())
        if not pedido:
            messages.error(request, "Não encontrei um pedido com esse código e e-mail. Confira o e-mail de confirmação.")
        else:
            servicos.sincronizar_correios_silencioso(pedido)
    etapas = []
    if pedido and pedido.etapa >= 0:
        for i, (titulo, texto) in enumerate(ETAPAS_RASTREIO):
            estado = "feito" if i < pedido.etapa else "atual" if i == pedido.etapa else "proximo"
            if pedido.status == "entregue" and i == 4:
                estado = "feito"
            detalhe = ""
            if i == 0:
                detalhe = f"{pedido.criado_em:%d/%m/%Y}"
            elif i == 3 and pedido.codigo_rastreio:
                detalhe = f"{pedido.transportadora} · {pedido.codigo_rastreio}".strip(" ·")
                ultimo = pedido.eventos_rastreio.first()
                if ultimo and pedido.status == "transito":
                    detalhe += f" · {ultimo.descricao}{' em ' + ultimo.local if ultimo.local else ''}"
            elif i == 4:
                if pedido.entregue_em:
                    detalhe = f"{pedido.cidade}/{pedido.uf} · {pedido.entregue_em:%d/%m/%Y}"
                elif pedido.previsao_entrega:
                    detalhe = f"{pedido.cidade}/{pedido.uf} · previsão {pedido.previsao_entrega:%d/%m/%Y}"
            etapas.append({"titulo": titulo, "texto": texto, "estado": estado, "detalhe": detalhe})
    # Trilhas entre as ilhas (viewBox 800×40): acesa até a etapa atual, com corrente na que está em andamento.
    trilhas = []
    for i in range(len(etapas) - 1):
        x = i * 200
        fundo = 30 if i % 2 == 0 else 20
        d = f"M{x} 1H{x + 46}V{fundo}H{x + 154}V1H{x + 200}"
        seguinte = etapas[i + 1]["estado"]
        estado = "acesa" if seguinte in ("feito", "atual") else "corrente" if etapas[i]["estado"] == "atual" else "base"
        trilhas.append({"d": d, "estado": estado})
    return render(request, "assistente/oficina_rastreio.html", {
        "form": form, "pedido": pedido, "etapas": etapas, "trilhas": trilhas,
        "eventos": pedido.eventos_rastreio.all() if pedido else [],
    })
