import json

from django.conf import settings
from django.http import HttpResponse, HttpResponseForbidden, JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods, require_POST

from . import whatsapp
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
    if not request.session.session_key:
        request.session.save()
    resposta, modo, _ = atender("site", request.session.session_key, str(texto)[:1000])
    return JsonResponse({"resposta": resposta, "modo": modo})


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
