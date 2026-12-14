"""Integração com a WhatsApp Cloud API (Meta)."""
import hashlib
import hmac
import logging

import requests
from django.conf import settings

log = logging.getLogger("assistente")
GRAPH_URL = "https://graph.facebook.com/v21.0/{}/messages"


def assinatura_valida(corpo: bytes, cabecalho: str) -> bool:
    """Confere o X-Hub-Signature-256 quando WHATSAPP_APP_SECRET está configurado."""
    if not settings.WHATSAPP_APP_SECRET:
        return True
    esperado = "sha256=" + hmac.new(settings.WHATSAPP_APP_SECRET.encode(), corpo, hashlib.sha256).hexdigest()
    return hmac.compare_digest(esperado, cabecalho or "")


def extrair_mensagens(payload):
    """Devolve [(numero, texto)] das mensagens de texto recebidas no webhook."""
    saida = []
    for entrada in payload.get("entry", []):
        for mudanca in entrada.get("changes", []):
            for msg in mudanca.get("value", {}).get("messages", []):
                if msg.get("type") == "text":
                    saida.append((msg.get("from", ""), msg["text"].get("body", "")))
    return saida


def enviar_texto(numero, texto) -> bool:
    """Envia a resposta pelo WhatsApp. Sem credenciais, só registra (modo demo)."""
    if not (settings.WHATSAPP_TOKEN and settings.WHATSAPP_PHONE_NUMBER_ID):
        log.info("[WhatsApp demo] para %s: %s", numero, texto)
        return False
    resp = requests.post(
        GRAPH_URL.format(settings.WHATSAPP_PHONE_NUMBER_ID),
        headers={"Authorization": f"Bearer {settings.WHATSAPP_TOKEN}"},
        json={"messaging_product": "whatsapp", "to": numero, "type": "text", "text": {"body": texto}},
        timeout=15,
    )
    if resp.status_code >= 400:
        log.error("WhatsApp API respondeu %s: %s", resp.status_code, resp.text[:300])
        return False
    return True
