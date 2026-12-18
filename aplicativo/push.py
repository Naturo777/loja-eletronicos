"""Notificações Web Push (VAPID) quando o status de um pedido muda.

Funciona no Android, Windows, macOS e Linux pelo navegador ou pelo app instalado,
e no iPhone/iPad (iOS 16.4+) só com o app adicionado à Tela de Início.
Sem VAPID_PUBLIC_KEY e VAPID_PRIVATE_KEY no .env, fica desligado.
"""
import json
import logging

from django.conf import settings
from django.urls import reverse
from django.utils import timezone

log = logging.getLogger("aplicativo.push")

MENSAGENS = {
    "separacao": ("Seu pedido está na bancada", "A Lumi está separando e testando os produtos do {codigo}."),
    "enviado": ("Saiu na van da Nexo", "O pedido {codigo} deixou a oficina."),
    "transito": ("Pedido em trânsito", "O pedido {codigo} está a caminho da sua cidade."),
    "entregue": ("Chegou!", "O pedido {codigo} foi entregue. Aproveite!"),
    "cancelado": ("Pedido cancelado", "O pedido {codigo} foi cancelado. Fale com a gente pelo WhatsApp se precisar."),
}


def ativo():
    return bool(settings.VAPID_PUBLIC_KEY and settings.VAPID_PRIVATE_KEY)


def mensagem_do_pedido(pedido):
    if pedido.status not in MENSAGENS:
        return None
    titulo, corpo = MENSAGENS[pedido.status]
    corpo = corpo.format(codigo=pedido.codigo)
    if pedido.status == "transito":
        ultimo = pedido.eventos_rastreio.first()
        if ultimo:
            corpo = f"{pedido.codigo}: {ultimo.descricao}" + (f" em {ultimo.local}" if ultimo.local else "") + "."
    url = reverse("assistente:oficina_rastreio") + f"?codigo={pedido.codigo}&email={pedido.email}"
    return {"titulo": titulo, "corpo": corpo, "url": url, "tag": f"pedido-{pedido.codigo}"}


def enviar(inscricao, dados):
    from pywebpush import WebPushException, webpush

    try:
        webpush(
            subscription_info=inscricao.como_dict(),
            data=json.dumps(dados, ensure_ascii=False),
            vapid_private_key=settings.VAPID_PRIVATE_KEY,
            vapid_claims={"sub": f"mailto:{settings.VAPID_CONTATO}"},
            ttl=60 * 60 * 24,
            timeout=10,
        )
    except WebPushException as e:
        status = getattr(e.response, "status_code", None)
        if status in (404, 410):  # o aparelho cancelou a inscrição
            inscricao.delete()
        else:
            log.warning("Push falhou (%s): %s", status, e)
        return False
    inscricao.ultimo_envio = timezone.now()
    inscricao.save(update_fields=["ultimo_envio"])
    return True


def avisar_pedido(pedido):
    if not ativo():
        return 0
    dados = mensagem_do_pedido(pedido)
    if not dados:
        return 0
    return sum(enviar(i, dados) for i in list(pedido.inscricoes_push.all()))
