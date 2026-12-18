"""Identifica a conversa do chat do site.

A conversa fica guardada na sessão (e não na chave da sessão, que muda no login),
então sobrevive à troca de página e a entrar na conta. Ela só recomeça quando o
cliente clica em "Reiniciar" no chat ou confirma um pedido.
"""
import secrets

CHAVE = "chat_conversa"


def conversa_atual(session, criar=True):
    cid = session.get(CHAVE)
    if not cid and criar:
        cid = "site-" + secrets.token_hex(8)
        session[CHAVE] = cid
    return cid


def encerrar_conversa(session):
    session.pop(CHAVE, None)
