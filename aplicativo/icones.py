"""Ícones do app da Lumi, montados a partir da arte em pixel art da oficina.

A Lumi (static/img/lumi/lumi.webp) sobre a parede de tijolos verdes (static/img/oficina/parede.webp).
Gere de novo com: python manage.py gerar_icones
"""
from pathlib import Path

from django.conf import settings
from PIL import Image, ImageDraw, ImageEnhance

BASE = 1024


def _parede(tam):
    tijolo = Image.open(Path(settings.BASE_DIR) / "static/img/oficina/parede.webp").convert("RGB")
    escala = tam / 600  # tijolos no mesmo tamanho aparente em qualquer ícone
    tijolo = tijolo.resize((max(1, round(tijolo.width * escala * 1.6)), max(1, round(tijolo.height * escala * 1.6))), Image.LANCZOS)
    fundo = Image.new("RGB", (tam, tam))
    for y in range(0, tam, tijolo.height):
        for x in range(0, tam, tijolo.width):
            fundo.paste(tijolo, (x, y))
    return ImageEnhance.Brightness(fundo).enhance(.72)


def _icone(ocupacao):
    """ocupacao: altura da Lumi em fração do ícone (0.66 deixa tudo na zona segura do maskable)."""
    lumi = Image.open(Path(settings.BASE_DIR) / "static/img/lumi/lumi.webp").convert("RGBA")
    lumi = lumi.crop(lumi.getbbox())
    alto = round(BASE * ocupacao)
    lumi = lumi.resize((round(lumi.width * alto / lumi.height), alto), Image.LANCZOS)
    img = _parede(BASE).convert("RGBA")
    img.alpha_composite(lumi, ((BASE - lumi.width) // 2, (BASE - lumi.height) // 2))
    return img.convert("RGB")


def gerar(pasta):
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    normal, maskable = _icone(.9), _icone(.66)
    for tam in (192, 512):
        normal.resize((tam, tam), Image.LANCZOS).save(pasta / f"lumi-{tam}.png")
        maskable.resize((tam, tam), Image.LANCZOS).save(pasta / f"lumi-maskable-{tam}.png")
    normal.resize((180, 180), Image.LANCZOS).save(pasta / "apple-touch-icon.png")
    normal.resize((96, 96), Image.LANCZOS).save(pasta / "lumi-96.png")
    # ícone monocromático da barra de status das notificações (Android): silhueta da lâmpada
    lumi = Image.open(Path(settings.BASE_DIR) / "static/img/lumi/lumi.webp").convert("RGBA")
    lumi = lumi.crop(lumi.getbbox()).resize((60, 81), Image.LANCZOS)
    alfa = lumi.getchannel("A").point(lambda a: 255 if a > 140 else 0)
    mono = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
    mono.paste((255, 255, 255, 255), (18, 7), alfa)
    mono.save(pasta / "lumi-badge.png")
    return sorted(p.name for p in pasta.glob("*.png"))
