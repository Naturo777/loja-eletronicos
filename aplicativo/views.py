import json

from django.conf import settings
from django.http import HttpResponse, JsonResponse
from django.shortcuts import render
from django.templatetags.static import static
from django.urls import reverse
from django.views.decorators.cache import cache_control
from django.views.decorators.http import require_POST

from loja import servicos
from loja.models import Pedido

from . import VERSAO, push
from .models import InscricaoPush

MAX_PEDIDOS = 20


@cache_control(max_age=3600)
def manifest(request):
    icone = lambda nome: static(f"aplicativo/icones/{nome}")  # noqa: E731
    dados = {
        "id": "/oficina/",
        "name": "Lumi · Nexo Eletrônicos",
        "short_name": "Lumi",
        "description": "Compre com a Lumi na oficina da Nexo e acompanhe a entrega até a sua porta.",
        "lang": "pt-BR",
        "start_url": reverse("assistente:oficina") + "?origem=app",
        "scope": "/",
        "display": "standalone",
        "orientation": "any",
        "background_color": "#0e1311",
        "theme_color": "#0e1311",
        "categories": ["shopping"],
        "icons": [
            {"src": icone("lumi-192.png"), "sizes": "192x192", "type": "image/png"},
            {"src": icone("lumi-512.png"), "sizes": "512x512", "type": "image/png"},
            {"src": icone("lumi-maskable-192.png"), "sizes": "192x192", "type": "image/png", "purpose": "maskable"},
            {"src": icone("lumi-maskable-512.png"), "sizes": "512x512", "type": "image/png", "purpose": "maskable"},
        ],
        "shortcuts": [
            {"name": "Rastrear pedido", "url": reverse("assistente:oficina_rastreio"),
             "icons": [{"src": icone("lumi-96.png"), "sizes": "96x96"}]},
            {"name": "Ver produtos", "url": reverse("loja:catalogo"),
             "icons": [{"src": icone("lumi-96.png"), "sizes": "96x96"}]},
            {"name": "Carrinho", "url": reverse("loja:carrinho"),
             "icons": [{"src": icone("lumi-96.png"), "sizes": "96x96"}]},
        ],
    }
    return HttpResponse(json.dumps(dados, ensure_ascii=False), content_type="application/manifest+json")


def service_worker(request):
    precache = [
        reverse("assistente:oficina"), reverse("assistente:oficina_rastreio"), reverse("aplicativo:offline"),
        static("css/oficina.css"), static("css/pixel.css"), static("js/oficina.js"),
        static("fonts/pixelify-sans-latin-wght-normal.woff2"), static("aplicativo/app.css"), static("aplicativo/app.js"),
        static("img/oficina/cena.webp"), static("img/oficina/frente.webp"), static("img/oficina/parede.webp"), static("img/oficina/chao.webp"),
        static("img/lumi/lumi.webp"), static("img/lumi/lumi-400.webp"), static("img/lumi/lumi-rosto.webp"),
        static("aplicativo/icones/lumi-192.png"), static("aplicativo/icones/lumi-badge.png"),
    ]
    resp = render(request, "aplicativo/sw.js", {"versao": VERSAO, "precache": json.dumps(precache),
                                                "offline": reverse("aplicativo:offline")},
                  content_type="text/javascript")
    resp["Service-Worker-Allowed"] = "/"
    resp["Cache-Control"] = "no-cache"
    return resp


def offline(request):
    return render(request, "aplicativo/offline.html")


def _pedidos_validos(lista):
    pedidos = []
    for item in (lista or [])[:MAX_PEDIDOS]:
        if not isinstance(item, dict):
            continue
        codigo, email = str(item.get("codigo", "")).strip(), str(item.get("email", "")).strip()
        p = Pedido.objects.filter(codigo__iexact=codigo, email__iexact=email).first() if codigo and email else None
        if p:
            pedidos.append(p)
    return pedidos


def _json(request):
    try:
        return json.loads(request.body or b"{}")
    except json.JSONDecodeError:
        return None


@require_POST
def meus_pedidos(request):
    """Situação dos pedidos guardados neste aparelho (código + e-mail ficam só no aparelho)."""
    dados = _json(request)
    if dados is None:
        return JsonResponse({"erro": "JSON inválido"}, status=400)
    saida = []
    for p in _pedidos_validos(dados.get("pedidos")):
        servicos.sincronizar_correios_silencioso(p)
        ultimo = p.eventos_rastreio.first()
        saida.append({
            "codigo": p.codigo, "email": p.email, "status": p.status, "status_texto": p.get_status_display(),
            "etapa": p.etapa, "criado_em": p.criado_em.strftime("%d/%m/%Y"),
            "previsao": p.previsao_entrega.strftime("%d/%m/%Y") if p.previsao_entrega else "",
            "ultimo_evento": f"{ultimo.descricao}" + (f" · {ultimo.local}" if ultimo.local else "") if ultimo else "",
            "avisos": p.inscricoes_push.exists() if push.ativo() else False,
            "url": reverse("assistente:oficina_rastreio") + f"?codigo={p.codigo}&email={p.email}",
        })
    return JsonResponse({"pedidos": saida})


def push_chave(request):
    return JsonResponse({"ativo": push.ativo(), "chave": settings.VAPID_PUBLIC_KEY if push.ativo() else ""})


@require_POST
def push_inscrever(request):
    if not push.ativo():
        return JsonResponse({"erro": "Notificações desligadas nesta loja."}, status=503)
    dados = _json(request)
    sub = (dados or {}).get("inscricao") or {}
    chaves = sub.get("keys") or {}
    endpoint = str(sub.get("endpoint", ""))
    if not endpoint.startswith("https://") or not chaves.get("p256dh") or not chaves.get("auth"):
        return JsonResponse({"erro": "Inscrição inválida."}, status=400)
    pedidos = _pedidos_validos(dados.get("pedidos"))
    if not pedidos:
        return JsonResponse({"erro": "Não encontrei esse pedido com esse e-mail."}, status=404)
    insc, _ = InscricaoPush.objects.update_or_create(
        endpoint=endpoint[:600], defaults={"p256dh": chaves["p256dh"][:200], "auth": chaves["auth"][:60]})
    insc.pedidos.add(*pedidos)
    return JsonResponse({"ok": True, "pedidos": [p.codigo for p in pedidos]})


@require_POST
def push_cancelar(request):
    dados = _json(request) or {}
    insc = InscricaoPush.objects.filter(endpoint=str(dados.get("endpoint", ""))[:600]).first()
    if insc:
        codigos = [str(c).upper() for c in dados.get("codigos") or []]
        if codigos:
            insc.pedidos.remove(*insc.pedidos.filter(codigo__in=codigos))
            if not insc.pedidos.exists():
                insc.delete()
        else:
            insc.delete()
    return JsonResponse({"ok": True})
