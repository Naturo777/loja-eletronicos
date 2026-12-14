"""Ilustrações vetoriais originais dos produtos (SVG 600x450).

Gera um arquivo por produto em static/img/produtos/<slug>.svg. As marcas são fictícias,
então os desenhos são renders genéricos de cada tipo de aparelho, com a cor de cada modelo.
Uso: python manage.py gerar_imagens
"""

TELA = """<linearGradient id="tela" x1="0" y1="0" x2="1" y2="1">
  <stop offset="0" stop-color="#2e1065"/><stop offset=".55" stop-color="#7c3aed"/><stop offset="1" stop-color="#f0abfc"/></linearGradient>
<radialGradient id="brilho" cx=".3" cy=".2" r=".9"><stop offset="0" stop-color="#fff" stop-opacity=".35"/><stop offset=".5" stop-color="#fff" stop-opacity="0"/></radialGradient>
<radialGradient id="sombra"><stop offset="0" stop-color="#000" stop-opacity=".55"/><stop offset="1" stop-color="#000" stop-opacity="0"/></radialGradient>"""


def _corpo(id_, c1, c2):
    return f'<linearGradient id="{id_}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c1}"/><stop offset="1" stop-color="{c2}"/></linearGradient>'


def _svg(defs, corpo, sombra=(300, 400, 200, 18)):
    x, y, rx, ry = sombra
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 450" role="img">'
            f'<defs>{TELA}{defs}</defs>'
            f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" fill="url(#sombra)"/>{corpo}</svg>')


def _onda(x, y, w, h):
    """Ondas decorativas do papel de parede."""
    return (f'<path d="M{x} {y + h * .62} C{x + w * .3} {y + h * .45},{x + w * .55} {y + h * .85},{x + w} {y + h * .6}'
            f' L{x + w} {y + h} L{x} {y + h}Z" fill="#c084fc" opacity=".35"/>'
            f'<path d="M{x} {y + h * .78} C{x + w * .35} {y + h * .62},{x + w * .6} {y + h * .98},{x + w} {y + h * .76}'
            f' L{x + w} {y + h} L{x} {y + h}Z" fill="#1e1b4b" opacity=".45"/>')


def celular(c1, c2, cameras=2, traseira=True):
    d = _corpo("c", c1, c2)
    corpo = ""
    if traseira:  # verso atrás, levemente girado
        corpo += (f'<g transform="rotate(-12 360 230)"><rect x="300" y="70" width="170" height="320" rx="30" fill="url(#c)"/>'
                  f'<rect x="318" y="88" width="{70 if cameras < 3 else 84}" height="{110 if cameras < 3 else 92}" rx="20" fill="#000" opacity=".25"/>')
        pos = [(345, 115), (345, 165)] if cameras < 3 else [(340, 112), (376, 112), (340, 152)]
        for cx, cy in pos:
            corpo += f'<circle cx="{cx}" cy="{cy}" r="17" fill="#0b0a10" stroke="{c1}" stroke-width="4"/><circle cx="{cx - 5}" cy="{cy - 5}" r="4" fill="#6366f1" opacity=".8"/>'
        corpo += f'<circle cx="{375 if cameras < 3 else 380}" cy="{165 if cameras < 3 else 155}" r="6" fill="#fde68a"/></g>'
    corpo += (f'<rect x="170" y="55" width="180" height="345" rx="32" fill="url(#c)"/>'
              f'<rect x="180" y="65" width="160" height="325" rx="25" fill="#0b0a10"/>'
              f'<rect x="187" y="72" width="146" height="311" rx="20" fill="url(#tela)"/>{_onda(187, 72, 146, 311)}'
              f'<rect x="240" y="80" width="40" height="11" rx="6" fill="#0b0a10"/>'
              f'<text x="260" y="150" font-family="Segoe UI,Arial" font-size="38" font-weight="300" fill="#fff" text-anchor="middle">10:24</text>'
              f'<rect x="187" y="72" width="146" height="311" rx="20" fill="url(#brilho)"/>'
              f'<rect x="347" y="130" width="5" height="44" rx="2" fill="{c2}"/>')
    return _svg(d, corpo)


def dobravel(c1, c2):
    d = _corpo("c", c1, c2)
    corpo = (f'<rect x="120" y="70" width="360" height="320" rx="28" fill="url(#c)"/>'
             f'<rect x="130" y="80" width="340" height="300" rx="20" fill="#0b0a10"/>'
             f'<rect x="137" y="87" width="326" height="286" rx="15" fill="url(#tela)"/>{_onda(137, 87, 326, 286)}'
             f'<line x1="300" y1="87" x2="300" y2="373" stroke="#fff" stroke-opacity=".18" stroke-width="2"/>'
             f'<rect x="150" y="105" width="130" height="70" rx="14" fill="#fff" opacity=".18"/>'
             f'<rect x="320" y="105" width="130" height="150" rx="14" fill="#fff" opacity=".14"/>'
             f'<circle cx="420" cy="98" r="5" fill="#0b0a10"/>'
             f'<rect x="137" y="87" width="326" height="286" rx="15" fill="url(#brilho)"/>')
    return _svg(d, corpo, (300, 405, 230, 16))


def notebook(c1, c2, fino=False):
    d = _corpo("c", c1, c2) + _corpo("b", c2, c1)
    h = 12 if fino else 20
    corpo = (f'<rect x="135" y="60" width="330" height="225" rx="14" fill="url(#c)"/>'
             f'<rect x="145" y="70" width="310" height="205" rx="8" fill="#0b0a10"/>'
             f'<rect x="152" y="77" width="296" height="186" rx="4" fill="url(#tela)"/>{_onda(152, 77, 296, 186)}'
             f'<rect x="170" y="95" width="110" height="80" rx="8" fill="#fff" opacity=".16"/>'
             f'<rect x="152" y="77" width="296" height="186" rx="4" fill="url(#brilho)"/>'
             f'<path d="M95 290 H505 L540 {300 + h} Q540 {312 + h} 528 {312 + h} H72 Q60 {312 + h} 60 {300 + h}Z" fill="url(#b)"/>'
             f'<path d="M110 294 H490 L515 {303 + h * .4} H85Z" fill="#000" opacity=".18"/>'
             f'<rect x="255" y="{300 + h * .45}" width="90" height="{6 + h * .25}" rx="3" fill="#000" opacity=".2"/>')
    return _svg(d, corpo, (300, 345, 260, 16))


def tablet(c1, c2, capa=None):
    d = _corpo("c", c1, c2)
    corpo = ""
    if capa:
        corpo += f'<rect x="118" y="58" width="364" height="324" rx="44" fill="{capa}"/><rect x="104" y="180" width="20" height="80" rx="8" fill="{capa}"/>'
    corpo += (f'<rect x="130" y="70" width="340" height="300" rx="30" fill="url(#c)"/>'
              f'<rect x="142" y="82" width="316" height="276" rx="20" fill="#0b0a10"/>'
              f'<rect x="150" y="90" width="300" height="260" rx="14" fill="url(#tela)"/>{_onda(150, 90, 300, 260)}')
    for i in range(4):
        for j in range(2):
            corpo += f'<rect x="{172 + i * 68}" y="{112 + j * 66}" width="44" height="44" rx="12" fill="#fff" opacity="{.28 - j * .06}"/>'
    corpo += f'<circle cx="300" cy="76" r="3.5" fill="#0b0a10"/><rect x="150" y="90" width="300" height="260" rx="14" fill="url(#brilho)"/>'
    return _svg(d, corpo, (300, 400, 220, 16))


def tv(largura=380, base="pes"):
    d = _corpo("c", "#3f3f46", "#0b0a10")
    x = 300 - largura / 2
    h = largura * 0.58
    y = 330 - h
    corpo = (f'<rect x="{x}" y="{y}" width="{largura}" height="{h}" rx="8" fill="url(#c)"/>'
             f'<rect x="{x + 6}" y="{y + 6}" width="{largura - 12}" height="{h - 12}" rx="3" fill="url(#tela)"/>'
             f'{_onda(x + 6, y + 6, largura - 12, h - 12)}'
             f'<circle cx="{x + largura * .72}" cy="{y + h * .32}" r="{h * .14}" fill="#fde68a" opacity=".85"/>'
             f'<rect x="{x + 6}" y="{y + 6}" width="{largura - 12}" height="{h - 12}" rx="3" fill="url(#brilho)"/>')
    if base == "pes":
        corpo += (f'<path d="M{x + 40} 330 l-14 44 h12 l18 -44z" fill="#27272a"/>'
                  f'<path d="M{x + largura - 40} 330 l14 44 h-12 l-18 -44z" fill="#27272a"/>')
    else:
        corpo += f'<rect x="285" y="330" width="30" height="34" fill="#27272a"/><rect x="215" y="362" width="170" height="12" rx="6" fill="#3f3f46"/>'
    return _svg(d, corpo, (300, 384, largura / 2 + 10, 12))


def fone_tws(c1, c2):
    d = _corpo("c", c1, c2)
    corpo = (f'<rect x="150" y="190" width="200" height="150" rx="70" fill="url(#c)"/>'
             f'<line x1="158" y1="240" x2="342" y2="240" stroke="#000" stroke-opacity=".18" stroke-width="3"/>'
             f'<circle cx="250" cy="290" r="5" fill="#34d399"/>')
    for (cx, cy, r) in ((375, 165, -20), (435, 205, 25)):
        corpo += (f'<g transform="rotate({r} {cx} {cy})"><ellipse cx="{cx}" cy="{cy}" rx="34" ry="40" fill="url(#c)"/>'
                  f'<rect x="{cx - 12}" y="{cy + 20}" width="24" height="80" rx="12" fill="url(#c)"/>'
                  f'<ellipse cx="{cx - 8}" cy="{cy - 6}" rx="16" ry="18" fill="#000" opacity=".2"/></g>')
    return _svg(d, corpo, (310, 370, 210, 16))


def headphone(c1, c2, rgb=False):
    d = _corpo("c", c1, c2)
    corpo = (f'<path d="M165 250 C165 95, 435 95, 435 250" fill="none" stroke="url(#c)" stroke-width="26" stroke-linecap="round"/>'
             f'<path d="M190 205 C200 125, 400 125, 410 205" fill="none" stroke="#000" stroke-opacity=".25" stroke-width="16" stroke-linecap="round"/>')
    for x in (165, 435):
        corpo += (f'<rect x="{x - 48}" y="220" width="96" height="140" rx="44" fill="url(#c)"/>'
                  f'<rect x="{x - 32}" y="236" width="64" height="108" rx="30" fill="#000" opacity=".25"/>')
        if rgb:
            corpo += f'<rect x="{x - 40}" y="228" width="80" height="124" rx="38" fill="none" stroke="#a855f7" stroke-width="4"/>'
    if rgb:
        corpo += '<path d="M392 330 q40 30 20 70" fill="none" stroke="#3f3f46" stroke-width="10" stroke-linecap="round"/><circle cx="412" cy="402" r="12" fill="#3f3f46"/>'
    return _svg(d, corpo, (300, 385, 200, 16))


def caixa_som(c1, c2):
    d = _corpo("c", c1, c2)
    corpo = (f'<rect x="210" y="90" width="180" height="290" rx="80" fill="url(#c)"/>'
             f'<rect x="226" y="130" width="148" height="210" rx="60" fill="#000" opacity=".22"/>')
    for i in range(9):
        for j in range(5):
            corpo += f'<circle cx="{246 + j * 27}" cy="{150 + i * 21}" r="3.2" fill="#000" opacity=".35"/>'
    corpo += f'<rect x="270" y="100" width="60" height="12" rx="6" fill="#fff" opacity=".35"/><circle cx="300" cy="360" r="5" fill="#34d399"/>'
    return _svg(d, corpo, (300, 392, 140, 14))


def soundbar():
    d = _corpo("c", "#3f3f46", "#0b0a10")
    corpo = ('<rect x="60" y="200" width="380" height="64" rx="32" fill="url(#c)"/>'
             '<rect x="80" y="212" width="340" height="40" rx="20" fill="#000" opacity=".35"/>'
             '<circle cx="250" cy="232" r="4" fill="#a78bfa"/>'
             '<rect x="400" y="150" width="140" height="230" rx="22" fill="url(#c)"/>'
             '<circle cx="470" cy="280" r="50" fill="#000" opacity=".4"/><circle cx="470" cy="280" r="22" fill="#27272a"/>'
             '<circle cx="470" cy="190" r="6" fill="#a78bfa"/>')
    return _svg(d, corpo, (300, 392, 250, 14))


def console():
    d = _corpo("c", "#fafafa", "#d4d4d8") + _corpo("p", "#27272a", "#0b0a10")
    corpo = ('<path d="M190 60 H330 Q350 60 350 80 V380 H170 V80 Q170 60 190 60Z" fill="url(#c)"/>'
             '<rect x="240" y="60" width="40" height="320" fill="url(#p)"/>'
             '<path d="M190 60 H240 V380 H170 V80 Q170 60 190 60Z" fill="#fff" opacity=".5"/>'
             '<circle cx="260" cy="100" r="6" fill="#a78bfa"/>'
             '<rect x="150" y="372" width="220" height="16" rx="8" fill="#a1a1aa"/>'
             + _controle_g(440, 300, .7, "#fafafa", "#d4d4d8"))
    return _svg(d, corpo, (330, 392, 220, 14))


def _controle_g(cx, cy, s, c1, c2):
    return (f'<g transform="translate({cx} {cy}) scale({s})">'
            f'<path d="M-130 -40 Q-150 -70 -90 -75 H90 Q150 -70 130 -40 L160 60 Q165 100 125 95 Q95 90 70 45 H-70 Q-95 90 -125 95 Q-165 100 -160 60Z" fill="{c1}" stroke="{c2}" stroke-width="4"/>'
            f'<circle cx="-75" cy="-20" r="26" fill="#27272a"/><circle cx="35" cy="20" r="22" fill="#27272a"/>'
            f'<circle cx="80" cy="-40" r="9" fill="#a78bfa"/><circle cx="100" cy="-20" r="9" fill="#f472b6"/>'
            f'<circle cx="60" cy="-20" r="9" fill="#34d399"/><circle cx="80" cy="0" r="9" fill="#60a5fa"/>'
            f'<path d="M-40 12 h12 v-12 h12 v12 h12 v12 h-12 v12 h-12 v-12 h-12z" fill="#27272a" transform="translate(-20 0)"/></g>')


def controle():
    return _svg("", _controle_g(300, 230, 1.45, "#4c3a8a", "#a78bfa"), (300, 385, 220, 16))


def relogio(c1, c2, pulseira="#27272a", redondo=False, banda=False):
    d = _corpo("c", c1, c2)
    if banda:
        corpo = (f'<path d="M240 70 Q300 50 360 70 L350 380 Q300 400 250 380Z" fill="{pulseira}"/>'
                 f'<rect x="250" y="150" width="100" height="150" rx="40" fill="url(#c)"/>'
                 f'<rect x="262" y="164" width="76" height="122" rx="30" fill="#0b0a10"/>'
                 f'<text x="300" y="220" font-family="Segoe UI,Arial" font-size="26" fill="#fff" text-anchor="middle">8.452</text>'
                 f'<text x="300" y="246" font-family="Segoe UI,Arial" font-size="13" fill="#a78bfa" text-anchor="middle">passos</text>'
                 f'<path d="M278 266 h10 l6 -10 l8 18 l6 -8 h14" fill="none" stroke="#f472b6" stroke-width="3"/>')
        return _svg(d, corpo, (300, 400, 90, 10))
    corpo = (f'<rect x="250" y="40" width="100" height="380" rx="30" fill="{pulseira}"/>'
             f'<rect x="205" y="120" width="190" height="215" rx="{95 if redondo else 52}" fill="url(#c)"/>'
             f'<rect x="398" y="190" width="12" height="40" rx="5" fill="{c2}"/>'
             f'<rect x="218" y="133" width="164" height="189" rx="{82 if redondo else 42}" fill="#0b0a10"/>'
             f'<circle cx="300" cy="227" r="62" fill="none" stroke="#7c3aed" stroke-width="10" stroke-dasharray="290 400" transform="rotate(-90 300 227)"/>'
             f'<circle cx="300" cy="227" r="46" fill="none" stroke="#34d399" stroke-width="10" stroke-dasharray="200 400" transform="rotate(-90 300 227)"/>'
             f'<text x="300" y="236" font-family="Segoe UI,Arial" font-size="26" fill="#fff" text-anchor="middle">10:24</text>')
    return _svg(d, corpo, (300, 425, 110, 10))


def carregador():
    d = _corpo("c", "#fafafa", "#d4d4d8")
    corpo = ('<rect x="200" y="140" width="170" height="190" rx="30" fill="url(#c)"/>'
             '<rect x="240" y="100" width="12" height="50" rx="4" fill="#a1a1aa"/><rect x="318" y="100" width="12" height="50" rx="4" fill="#a1a1aa"/>'
             '<rect x="262" y="300" width="46" height="14" rx="7" fill="#27272a"/>'
             '<text x="285" y="240" font-family="Segoe UI,Arial" font-size="34" font-weight="700" fill="#7c3aed" text-anchor="middle">65W</text>'
             '<path d="M285 330 C285 380, 420 360, 430 300 S520 240, 540 280" fill="none" stroke="#e4e4e7" stroke-width="12" stroke-linecap="round"/>')
    return _svg(d, corpo, (330, 392, 200, 14))


def power_bank():
    d = _corpo("c", "#3f3f46", "#0b0a10")
    corpo = ('<g transform="rotate(-8 300 230)"><rect x="170" y="110" width="260" height="230" rx="32" fill="url(#c)"/>'
             '<rect x="190" y="130" width="220" height="190" rx="22" fill="#fff" opacity=".05"/>'
             '<rect x="205" y="300" width="34" height="10" rx="5" fill="#a78bfa"/><rect x="247" y="300" width="34" height="10" rx="5" fill="#a78bfa"/>'
             '<rect x="289" y="300" width="34" height="10" rx="5" fill="#a78bfa"/><rect x="331" y="300" width="34" height="10" rx="5" fill="#52525b"/>'
             '<text x="300" y="230" font-family="Segoe UI,Arial" font-size="30" font-weight="700" fill="#e4e4e7" text-anchor="middle">20.000</text>'
             '<text x="300" y="258" font-family="Segoe UI,Arial" font-size="16" fill="#a1a1aa" text-anchor="middle">mAh</text></g>')
    return _svg(d, corpo)


def cabo():
    corpo = ''.join(f'<ellipse cx="300" cy="{240 + i * 6}" rx="{150 - i * 4}" ry="{70 - i * 2}" fill="none" stroke="#7c3aed" stroke-width="12" opacity="{1 - i * .08}"/>' for i in range(6))
    corpo += ('<path d="M420 250 C480 240, 500 170, 470 130" fill="none" stroke="#7c3aed" stroke-width="12" stroke-linecap="round"/>'
              '<rect x="452" y="80" width="36" height="58" rx="10" fill="#d4d4d8"/><rect x="460" y="64" width="20" height="22" rx="5" fill="#a1a1aa"/>'
              '<path d="M180 250 C120 270, 100 330, 140 360" fill="none" stroke="#7c3aed" stroke-width="12" stroke-linecap="round"/>'
              '<rect x="125" y="352" width="36" height="58" rx="10" fill="#d4d4d8" transform="rotate(-20 143 380)"/>')
    return _svg("", corpo, (300, 400, 210, 14))


def mouse():
    d = _corpo("c", "#3f3f46", "#0b0a10")
    corpo = ('<path d="M300 70 C390 70, 410 170, 405 260 C400 350, 350 390, 300 390 C250 390, 200 350, 195 260 C190 170, 210 70, 300 70Z" fill="url(#c)"/>'
             '<path d="M300 72 V190" stroke="#000" stroke-opacity=".5" stroke-width="3"/>'
             '<rect x="290" y="105" width="20" height="44" rx="10" fill="#7c3aed"/>'
             '<path d="M205 190 Q300 215 395 190" fill="none" stroke="#000" stroke-opacity=".3" stroke-width="3"/>'
             '<ellipse cx="260" cy="130" rx="40" ry="50" fill="#fff" opacity=".06"/>')
    return _svg(d, corpo, (300, 400, 130, 14))


def teclado():
    d = _corpo("c", "#27272a", "#0b0a10")
    corpo = '<g transform="skewX(-14) translate(60 0)"><rect x="60" y="150" width="460" height="190" rx="18" fill="url(#c)"/>'
    for i in range(5):
        for j in range(14):
            cor = "#7c3aed" if (i, j) in ((0, 0), (4, 13), (3, 12)) else "#3f3f46"
            corpo += f'<rect x="{76 + j * 31.5}" y="{164 + i * 33}" width="26" height="27" rx="5" fill="{cor}"/>'
    corpo += '<rect x="170" y="296" width="220" height="27" rx="5" fill="#52525b"/></g>'
    return _svg(d, corpo, (300, 372, 260, 14))


def webcam():
    d = _corpo("c", "#3f3f46", "#0b0a10")
    corpo = ('<rect x="170" y="130" width="260" height="100" rx="50" fill="url(#c)"/>'
             '<circle cx="300" cy="180" r="40" fill="#0b0a10" stroke="#52525b" stroke-width="6"/>'
             '<circle cx="300" cy="180" r="20" fill="#312e81"/><circle cx="292" cy="172" r="6" fill="#a78bfa"/>'
             '<circle cx="380" cy="180" r="5" fill="#34d399"/>'
             '<path d="M270 230 h60 l20 60 h-100z" fill="#27272a"/><rect x="200" y="285" width="200" height="22" rx="8" fill="#3f3f46"/>')
    return _svg(d, corpo, (300, 330, 150, 12))


DESENHOS = {
    "smartphone-orion-s12-128-gb": lambda: celular("#52525b", "#18181b"),
    "smartphone-orion-s12-pro-256-gb": lambda: celular("#e7e5e4", "#a8a29e", cameras=3),
    "smartphone-vela-a5-64-gb": lambda: celular("#6ee7b7", "#0f766e"),
    "smartphone-kairo-x-fold": lambda: dobravel("#1e1b4b", "#4c1d95"),
    "notebook-atlas-14-core-i5-16-gb": lambda: notebook("#e4e4e7", "#a1a1aa"),
    "notebook-atlas-16-ryzen-7-32-gb": lambda: notebook("#3f3f46", "#18181b"),
    "notebook-pena-air-13-8-gb": lambda: notebook("#fde68a", "#d6a75c", fino=True),
    "tablet-lume-tab-11-128-gb": lambda: tablet("#71717a", "#27272a"),
    "tablet-lume-tab-kids-8": lambda: tablet("#e4e4e7", "#a1a1aa", capa="#f97316"),
    "smart-tv-horizon-50-4k": lambda: tv(380, "pes"),
    "smart-tv-horizon-65-qled": lambda: tv(470, "centro"),
    "fone-eco-buds-pro-com-cancelamento-de-ruido": lambda: fone_tws("#fafafa", "#d4d4d8"),
    "headphone-eco-studio-700": lambda: headphone("#a78bfa", "#4c1d95"),
    "caixa-de-som-pulse-go-a-prova-dagua": lambda: caixa_som("#0ea5e9", "#0c4a6e"),
    "soundbar-pulse-cinema-21": soundbar,
    "console-nebula-one-1-tb": console,
    "controle-sem-fio-nebula": controle,
    "headset-gamer-raio-71": lambda: headphone("#3f3f46", "#0b0a10", rgb=True),
    "smartwatch-pulso-fit-3": lambda: relogio("#52525b", "#18181b", pulseira="#7c3aed"),
    "pulseira-inteligente-pulso-band": lambda: relogio("#27272a", "#0b0a10", pulseira="#f472b6", banda=True),
    "carregador-turbo-usb-c-65-w": carregador,
    "power-bank-20000-mah": power_bank,
    "cabo-usb-c-trancado-2-m": cabo,
    "mouse-sem-fio-silencio": mouse,
    "teclado-mecanico-tecla-k2": teclado,
    "webcam-visio-full-hd": webcam,
}

# Para produtos novos sem desenho próprio: um genérico por categoria
POR_CATEGORIA = {
    "smartphone": lambda: celular("#52525b", "#18181b"), "notebook": lambda: notebook("#a1a1aa", "#52525b"),
    "tablet": lambda: tablet("#71717a", "#27272a"), "audio": lambda: headphone("#a78bfa", "#4c1d95"),
    "tv": lambda: tv(400), "game": controle, "relogio": lambda: relogio("#52525b", "#18181b"),
    "acessorio": carregador,
}


def desenho(produto):
    f = DESENHOS.get(produto.slug) or POR_CATEGORIA.get(produto.categoria.icone, carregador)
    return f()
