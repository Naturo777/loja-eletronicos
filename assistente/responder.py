"""Cérebro do assistente virtual, usado pelo chat do site e pelo WhatsApp.

Com ASSISTENTE_IA=1 responde com a API do Claude; sem isso (ou se a API falhar),
usa um modo demo por regras que consulta o catálogo e os pedidos de verdade.
"""
import logging
import re
import unicodedata

from django.conf import settings
from django.utils import timezone

from loja.models import Pedido, Produto
from loja.servicos import FRETE_GRATIS_A_PARTIR, sincronizar_correios_silencioso

log = logging.getLogger("assistente")

POLITICAS = f"""- Frete grátis em compras a partir de R$ {FRETE_GRATIS_A_PARTIR:.2f}. Abaixo disso: RJ R$ 19,90; SP, MG e ES R$ 24,90; demais estados R$ 39,90.
- Prazo de entrega: até 7 dias úteis após a confirmação do pagamento.
- Pagamento: Pix (5% de desconto), cartão em até 10x sem juros e boleto.
- Trocas e devoluções: até 7 dias após o recebimento (direito de arrependimento) e garantia de 12 meses do fabricante.
- Atendimento humano: segunda a sábado, das 9h às 18h, pelo WhatsApp da loja.
- Para acompanhar um pedido, o cliente informa o código (formato PED-XXXXXX) ou usa a página Rastrear pedido."""

RE_PEDIDO = re.compile(r"\bPED-?[A-Z0-9]{6}\b", re.I)


def _sem_acento(txt):
    return "".join(c for c in unicodedata.normalize("NFD", txt.lower()) if unicodedata.category(c) != "Mn")


def _brl(v):
    return f"R$ {v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _catalogo_texto():
    linhas = []
    for p in Produto.objects.filter(ativo=True).select_related("categoria").order_by("categoria__nome", "nome"):
        disp = "esgotado" if p.estoque == 0 else f"{p.estoque} em estoque"
        linhas.append(f"- {p.nome} ({p.categoria.nome}) · {_brl(p.preco_venda)} · {disp}")
    return "\n".join(linhas)


def _pedido_texto(codigo):
    codigo = codigo.upper()
    if not codigo.startswith("PED-"):
        codigo = "PED-" + codigo[3:]
    p = Pedido.objects.filter(codigo=codigo).first()
    if not p:
        return None, codigo
    if p.codigo_rastreio:
        sincronizar_correios_silencioso(p)
    txt = f"Pedido {p.codigo}: {p.get_status_display()}"
    if p.status == "entregue" and p.entregue_em:
        txt += f", entregue em {p.entregue_em:%d/%m/%Y}"
    elif p.status != "cancelado" and p.previsao_entrega:
        txt += f", previsão de entrega {p.previsao_entrega:%d/%m/%Y}"
    if p.codigo_rastreio:
        txt += f" (rastreio {p.transportadora} {p.codigo_rastreio})"
        ultimo = p.eventos_rastreio.first()
        if ultimo:
            onde = f" em {ultimo.local}" if ultimo.local else ""
            txt += f". Última atualização dos Correios, {timezone.localtime(ultimo.data_hora):%d/%m às %H:%M}: {ultimo.descricao}{onde}"
    return txt + ".", codigo


def responder(mensagem, historico=None):
    """Devolve (texto, modo). historico: lista de {"papel": "cliente"|"assistente", "texto": str}."""
    mensagem = (mensagem or "").strip()[:1000]
    if not mensagem:
        return "Pode me mandar sua dúvida?", "demo"
    if settings.ASSISTENTE_IA:
        try:
            return _responder_claude(mensagem, historico or []), "ia"
        except Exception:  # a loja não pode ficar sem resposta
            log.exception("Falha na API do Claude; usando o modo demo")
    return _responder_demo(mensagem), "demo"


# ---------- Claude ----------

def _responder_claude(mensagem, historico):
    import anthropic

    client = anthropic.Anthropic()
    system = [{
        "type": "text",
        "text": (
            "Você é a Lumi, assistente virtual da Nexo Eletrônicos, uma loja online de eletrônicos. "
            "Responda em português do Brasil, com cordialidade e em no máximo 4 frases curtas, "
            "como numa conversa de WhatsApp. Use apenas as informações abaixo; se não souber, "
            "ofereça o atendimento humano. Nunca invente preços, prazos ou status de pedidos.\n\n"
            f"Políticas da loja:\n{POLITICAS}\n\nCatálogo atual:\n{_catalogo_texto()}"
        ),
        "cache_control": {"type": "ephemeral"},
    }]
    msgs = []
    for m in historico[-8:]:
        papel = "user" if m.get("papel") == "cliente" else "assistant"
        if m.get("texto"):
            msgs.append({"role": papel, "content": m["texto"][:1000]})
    while msgs and msgs[0]["role"] != "user":
        msgs.pop(0)
    conteudo = mensagem
    achado = RE_PEDIDO.search(mensagem)
    if achado:
        info, codigo = _pedido_texto(achado.group(0))
        conteudo += f"\n\n[Consulta interna da loja: {info or f'nenhum pedido {codigo} encontrado.'}]"
    msgs.append({"role": "user", "content": conteudo})

    resp = client.beta.messages.create(
        model=settings.ASSISTENTE_MODELO,
        max_tokens=1024,
        system=system,
        messages=msgs,
        output_config={"effort": "low"},
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
    )
    if resp.stop_reason == "refusal":
        return "Não consigo ajudar com isso por aqui. Posso te passar para um atendente humano?"
    texto = "".join(b.text for b in resp.content if b.type == "text").strip()
    return texto or _responder_demo(mensagem)


# ---------- Modo demo (regras) ----------

PALAVRAS_IGNORADAS = set("""quero queria gostaria comprar preco precos quanto custa tem voces vcs o a os as um uma
de do da dos das para pra com sem me mim meu minha e ou que qual quais algum alguma bom boa melhor
ola oi bom dia tarde noite produto produtos sobre ver mostrar mostra procuro procurando ai por favor""".split())


def _responder_demo(mensagem):
    t = _sem_acento(mensagem)

    achado = RE_PEDIDO.search(mensagem)
    if achado:
        info, codigo = _pedido_texto(achado.group(0))
        return info or f"Não encontrei o pedido {codigo}. Confira o código no e-mail de confirmação."
    if re.search(r"\b(pedido|rastre|entreg|chegou|chega)", t):
        return "Para ver seu pedido, me mande o código no formato PED-XXXXXX ou use a página Rastrear pedido. O prazo é de até 7 dias úteis."
    if re.search(r"\b(frete|envio)", t):
        return f"Frete grátis acima de {_brl(FRETE_GRATIS_A_PARTIR)}. Abaixo disso: RJ R$ 19,90; SP, MG e ES R$ 24,90; demais estados R$ 39,90."
    if re.search(r"\b(pix|pagamento|pagar|parcel|cartao|boleto)", t):
        return "Aceitamos Pix com 5% de desconto, cartão em até 10x sem juros e boleto."
    if re.search(r"\b(troca|trocar|devol|garantia|defeito|arrepend)", t):
        return "Você pode trocar ou devolver em até 7 dias após receber. Todos os produtos têm 12 meses de garantia do fabricante."
    if re.search(r"\b(humano|atendente|pessoa|horario|falar com)", t):
        return "Nosso time atende de segunda a sábado, das 9h às 18h, pelo WhatsApp da loja. Posso ajudar com mais alguma coisa enquanto isso?"

    termos = [w for w in re.findall(r"[a-z0-9]+", t) if len(w) > 2 and w not in PALAVRAS_IGNORADAS]
    if termos:
        achados = []
        for p in Produto.objects.filter(ativo=True).select_related("categoria"):
            base = _sem_acento(f"{p.nome} {p.categoria.nome} {p.descricao}")
            pontos = sum(1 for w in termos if w in base or w.rstrip("s") in base)
            if pontos:
                achados.append((pontos, p))
        if achados:
            achados.sort(key=lambda x: (-x[0], x[1].preco_venda))
            linhas = []
            for _, p in achados[:3]:
                disp = "esgotado" if p.estoque == 0 else "em estoque"
                linhas.append(f"• {p.nome}: {_brl(p.preco_venda)} ({disp})")
            return "Encontrei estas opções:\n" + "\n".join(linhas) + "\nQuer saber mais sobre alguma?"
    if re.search(r"\b(oi|ola|bom dia|boa tarde|boa noite|e ai)\b", t):
        return "Olá! Sou a Lumi, assistente virtual da Nexo Eletrônicos. Posso ajudar com produtos, frete, pagamento, trocas ou o status do seu pedido."
    return "Não entendi bem. Posso ajudar com produtos, frete, formas de pagamento, trocas ou o status do pedido (código PED-XXXXXX)."
