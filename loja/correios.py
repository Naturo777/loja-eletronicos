"""Integração com a API dos Correios (CWS): token + API Rastro.

Fluxo:
  1. POST {CORREIOS_API_URL}/token/v1/autentica/cartaopostagem
     Basic auth (usuário do Meu Correios + código de acesso gerado no CWS),
     corpo {"numero": <cartão de postagem>}. Devolve {"token", "expiraEm"}.
  2. GET {CORREIOS_API_URL}/srorastro/v1/objetos/{codigo}?resultado=T
     com Authorization: Bearer <token>. Devolve {"objetos": [{"eventos": [...]}]}.

Desde 2025 a API Rastro só responde objetos postados com o contrato da própria
loja, por isso a credencial tem que ser a do contrato da Nexo.
Sem credenciais no .env, a integração fica desligada e o rastreio continua manual.
"""
import logging
import re
from dataclasses import dataclass
from datetime import datetime

import requests
from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

log = logging.getLogger("loja.correios")

# Formato do objeto registrado: 2 letras + 9 dígitos + 2 letras (ex.: AB123456785BR).
RE_OBJETO = re.compile(r"^[A-Z]{2}\d{9}[A-Z]{2}$")
CACHE_TOKEN = "correios:token"
TIMEOUT = 15

# Eventos SRO que indicam entrega ao destinatário (tipos 01, 23 e 24 do BDE/BDI/BDR).
ENTREGUE = {("BDE", "01"), ("BDI", "01"), ("BDR", "01"), ("BDE", "23"), ("BDI", "23"),
            ("BDR", "23"), ("BDE", "24"), ("BDI", "24"), ("BDR", "24")}
POSTADO = {"PO", "DO"}  # postado / encaminhado da unidade de postagem


class CorreiosErro(Exception):
    pass


@dataclass
class Evento:
    codigo: str
    tipo: str
    descricao: str
    detalhe: str
    local: str
    data_hora: datetime

    @property
    def entregue(self):
        return (self.codigo, self.tipo) in ENTREGUE


def ativo():
    return bool(settings.CORREIOS_USUARIO and settings.CORREIOS_CODIGO_ACESSO and settings.CORREIOS_CARTAO_POSTAGEM)


def codigo_valido(codigo):
    """Formato AB123456789BR com o dígito verificador (9º dígito) correto."""
    codigo = (codigo or "").strip().upper()
    if not RE_OBJETO.match(codigo):
        return False
    numeros = [int(c) for c in codigo[2:11]]
    soma = sum(n * p for n, p in zip(numeros[:8], (8, 6, 4, 2, 3, 5, 9, 7)))
    dv = 11 - soma % 11
    dv = 0 if dv == 10 else 5 if dv == 11 else dv
    return numeros[8] == dv


def _token(renovar=False):
    if not renovar and (tok := cache.get(CACHE_TOKEN)):
        return tok
    try:
        r = requests.post(
            f"{settings.CORREIOS_API_URL}/token/v1/autentica/cartaopostagem",
            auth=(settings.CORREIOS_USUARIO, settings.CORREIOS_CODIGO_ACESSO),
            json={"numero": settings.CORREIOS_CARTAO_POSTAGEM},
            timeout=TIMEOUT,
        )
    except requests.RequestException as e:
        raise CorreiosErro(f"Sem conexão com os Correios: {e}") from e
    if r.status_code != 200:
        raise CorreiosErro(f"Correios recusaram a autenticação (HTTP {r.status_code}).")
    dados = r.json()
    tok = dados.get("token")
    if not tok:
        raise CorreiosErro("Resposta de autenticação sem token.")
    # Guarda até 5 min antes de expirar (o token costuma valer 24 h).
    validade = 3600
    if exp := dados.get("expiraEm"):
        try:
            fim = datetime.fromisoformat(exp)
            if timezone.is_naive(fim):
                fim = timezone.make_aware(fim)
            validade = max(60, int((fim - timezone.now()).total_seconds()) - 300)
        except ValueError:
            pass
    cache.set(CACHE_TOKEN, tok, validade)
    return tok


def _local(ev):
    end = (ev.get("unidade") or {}).get("endereco") or {}
    cidade, uf = end.get("cidade", ""), end.get("uf", "")
    local = f"{cidade}/{uf}" if cidade and uf else cidade or uf
    destino = ((ev.get("unidadeDestino") or {}).get("endereco") or {})
    if destino.get("cidade"):
        local += f" → {destino['cidade']}/{destino.get('uf', '')}".rstrip("/")
    return local.strip(" →")


def _data(texto):
    try:
        dt = datetime.fromisoformat(texto)
    except (TypeError, ValueError):
        return timezone.now()
    return timezone.make_aware(dt) if timezone.is_naive(dt) else dt


def rastrear(codigo):
    """Lista de Evento, do mais antigo ao mais recente. Levanta CorreiosErro."""
    if not ativo():
        raise CorreiosErro("Integração com os Correios não configurada.")
    codigo = codigo.strip().upper()
    if not codigo_valido(codigo):
        raise CorreiosErro(f"Código {codigo} não é um código válido dos Correios (ex.: AB123456785BR).")
    url = f"{settings.CORREIOS_API_URL}/srorastro/v1/objetos/{codigo}"
    for tentativa in (1, 2):
        try:
            r = requests.get(url, params={"resultado": "T"}, timeout=TIMEOUT,
                             headers={"Authorization": f"Bearer {_token(renovar=tentativa == 2)}",
                                      "Accept": "application/json"})
        except requests.RequestException as e:
            raise CorreiosErro(f"Sem conexão com os Correios: {e}") from e
        if r.status_code == 401 and tentativa == 1:
            continue  # token vencido: renova e tenta de novo
        break
    if r.status_code == 404:
        return []
    if r.status_code != 200:
        raise CorreiosErro(f"API Rastro respondeu HTTP {r.status_code}.")
    objetos = r.json().get("objetos") or []
    if not objetos:
        return []
    obj = objetos[0]
    if obj.get("mensagem") and not obj.get("eventos"):
        log.info("Correios %s: %s", codigo, obj["mensagem"])  # ex.: SRO-020 objeto não encontrado
        return []
    eventos = [
        Evento(
            codigo=e.get("codigo", ""), tipo=str(e.get("tipo", "")),
            descricao=e.get("descricao", "").strip(), detalhe=(e.get("detalhe") or "").strip(),
            local=_local(e), data_hora=_data(e.get("dtHrCriado")),
        )
        for e in obj.get("eventos", [])
    ]
    return sorted(eventos, key=lambda e: e.data_hora)
