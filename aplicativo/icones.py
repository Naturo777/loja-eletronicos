"""Desenha os ícones do app da Lumi (PNG) com Pillow.

A Lumi é a lâmpada da Oficina: vidro creme, rosca de cobre e o filamento que vira sorriso,
em arte chapada com contorno escuro, sobre o verde de máscara de solda da Nexo.
Gere de novo com: python manage.py gerar_icones
"""
from pathlib import Path

from PIL import Image, ImageDraw

FUNDO = (11, 18, 16)
TRILHA = (31, 47, 41)
VIDRO = (246, 236, 214)
HALO = (224, 138, 79)
COBRE = (224, 138, 79)
COBRE_ESCURO = (184, 100, 44)
CONTORNO = (14, 19, 17)
BASE = 1024


def _lumi(escala_conteudo, fundo_cheio=True, cantos=0.0):
    img = Image.new("RGBA", (BASE, BASE), FUNDO + (255,) if fundo_cheio else (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    if not fundo_cheio:
        d.rounded_rectangle([0, 0, BASE - 1, BASE - 1], radius=int(BASE * cantos), fill=FUNDO)
    # trilhas de circuito ao fundo
    s = BASE / 1024
    for y, x0, x1, x2 in ((180, 0, 160, 260), (840, 1024, 860, 760), (520, 0, 90, 150)):
        d.line([(x0 * s, y * s), (x1 * s, y * s), (x2 * s, (y + 80) * s)], fill=TRILHA, width=int(22 * s))
        d.ellipse([(x2 - 26) * s, (y + 54) * s, (x2 + 26) * s, (y + 106) * s], fill=TRILHA)

    k = escala_conteudo * s
    cx, cy = BASE / 2, BASE / 2 - 75 * k  # centro óptico entre halo e rosca

    def P(x, y):
        return (cx + x * k, cy + y * k)

    lw = max(2, int(18 * k))
    # halo chapado (a luz dela)
    r = 330
    halo = Image.new("RGBA", img.size, (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    hd.ellipse([*P(-r, -r - 30), *P(r, r - 30)], fill=(224, 138, 79, 60))
    img.alpha_composite(halo)
    d = ImageDraw.Draw(img)
    # vidro
    d.ellipse([*P(-230, -300), *P(230, 160)], fill=VIDRO, outline=CONTORNO, width=lw)
    d.polygon([P(-150, 90), P(150, 90), P(110, 250), P(-110, 250)], fill=VIDRO)
    d.line([P(-150, 92), P(-110, 250)], fill=CONTORNO, width=lw)
    d.line([P(150, 92), P(110, 250)], fill=CONTORNO, width=lw)
    # rosca de cobre
    for i, y in enumerate((250, 305, 360)):
        d.rounded_rectangle([*P(-125, y), *P(125, y + 55)], radius=int(22 * k),
                            fill=COBRE if i % 2 == 0 else COBRE_ESCURO, outline=CONTORNO, width=lw)
    d.polygon([P(-70, 415), P(70, 415), P(30, 470), P(-30, 470)], fill=CONTORNO)
    # olhos
    for x in (-85, 85):
        d.ellipse([*P(x - 26, -110), *P(x + 26, -40)], fill=CONTORNO)
    # filamento-sorriso
    d.arc([*P(-110, -60), *P(110, 120)], start=20, end=160, fill=COBRE_ESCURO, width=int(26 * k))
    # brilho no vidro
    d.arc([*P(-180, -250), *P(40, -30)], start=190, end=250, fill=(255, 255, 255), width=int(24 * k))
    return img


def gerar(pasta):
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    normal = _lumi(0.92)
    maskable = _lumi(0.66)  # conteúdo dentro da zona segura de 80%
    for tam in (192, 512):
        normal.resize((tam, tam), Image.LANCZOS).convert("RGB").save(pasta / f"lumi-{tam}.png")
        maskable.resize((tam, tam), Image.LANCZOS).convert("RGB").save(pasta / f"lumi-maskable-{tam}.png")
    normal.resize((180, 180), Image.LANCZOS).convert("RGB").save(pasta / "apple-touch-icon.png")
    normal.resize((96, 96), Image.LANCZOS).convert("RGB").save(pasta / "lumi-96.png")
    # ícone monocromático para a barra de status das notificações (Android)
    mono = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
    md = ImageDraw.Draw(mono)
    md.ellipse([24, 10, 72, 58], fill="white")
    md.polygon([(34, 50), (62, 50), (58, 66), (38, 66)], fill="white")
    md.rectangle([36, 68, 60, 76], fill="white")
    md.rectangle([38, 79, 58, 85], fill="white")
    mono.save(pasta / "lumi-badge.png")
    return sorted(p.name for p in pasta.glob("*.png"))
