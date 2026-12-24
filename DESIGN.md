---
name: Nexo Eletrônicos
description: Loja de eletrônicos com a cara de uma placa de circuito, em verde de máscara de solda e cobre.
colors:
  bg: "#0b1210"
  bg2: "#101a17"
  card: "#15211d"
  card2: "#1b2a25"
  linha: "#26372f"
  txt: "#eef2ef"
  txt2: "#b4c0b9"
  txt3: "#8a9890"
  cobre: "#e08a4f"
  cobre2: "#f0a875"
  cobre-escuro: "#b8642c"
  sobre-cobre: "#1a0f08"
  ok: "#34d399"
  painel-cobre: "#a0521f"
  painel-cobre-claro: "#f8e6d8"
typography:
  display:
    fontFamily: "Archivo, Segoe UI, Arial, sans-serif"
    fontWeight: 800
    fontVariation: "'wdth' 112"
    letterSpacing: "-0.01em"
  body:
    fontFamily: "Archivo, Segoe UI, Arial, sans-serif"
    fontWeight: 400
    lineHeight: 1.5
rounded:
  sm: "6px"
  md: "8px"
  lg: "12px"
components:
  button-primary:
    backgroundColor: "{colors.cobre}"
    textColor: "{colors.sobre-cobre}"
    rounded: "{rounded.md}"
  button-primary-hover:
    backgroundColor: "{colors.cobre2}"
    textColor: "{colors.sobre-cobre}"
---

# DESIGN.md · Nexo Eletrônicos

## Overview

**Estrela-guia: a placa de circuito.** O fundo é o verde-quase-preto de uma máscara de solda, o desenho de trilhas (`static/img/circuitos.svg`) aparece ao fundo e o destaque é o cobre das trilhas e dos contatos. Os títulos em Archivo expandida têm cara de ficha técnica de componente.

O painel do administrador (`painel.css`) é a versão clara, de livro-caixa, com o mesmo cobre mais escuro (`#a0521f`) para ter contraste sobre branco.

## Colors

- **Cobre**: botões principais, preço em destaque, estados ativos e o marcador de lista (um ponto de solda). O texto sobre cobre é sempre `sobre-cobre` (`#1a0f08`), nunca branco.
- **Verde `ok`**: confirmação e preço no Pix.
- Nada de roxo, violeta ou degradês com brilho.

## Typography

Archivo em tudo. Títulos e marca com `font-stretch: 112%`.

## Shapes

Cantos de 6 a 12 px. Pílulas só em filtros e etiquetas.

## Oficina da Lumi

Arte 2D chapada com contorno escuro de 3 px (`#0e1311`), no clima de desenho animado: garagem-oficina à noite com porta de enrolar aberta para a calçada (onde fica a van verde da Nexo), parede de ferramentas, bancada de aço e cabos de cobre. Desenhos originais em `static/img/oficina/` (fundo e primeiro plano separados para a Lumi ficar atrás da bancada).

- **Lumi**: lâmpada de vidro creme com rosca de cobre; o filamento vira o sorriso. Humores por `data-humor`: `ocioso` (pisca de vez em quando), `pensando` (filamento tremeluz), `escrevendo` (inclina para a tela), `feliz` (pedido confirmado, olhos fechados e luz mais forte) e `pausada` (luz apagada depois de um xingamento). O halo é chapado, sem desfoque: é a luz dela, não enfeite.
- **Tela holográfica**: o único elemento de cor fria (`#7ff0d0`), com linhas de varredura e cantos chanfrados. Pisca ao ser atualizada, como uma projeção. Mostra o pedido e o botão "Confirmar pedido".
- **Terminal de rastreio**: monitor de tubo creme na bancada que leva à área de rastreio; o radar gira e o cursor pisca.
- **Rastreio**: a tela do monitor em verde de fósforo; a linha do tempo é um circuito (ilhas de solda e trilhas ortogonais em cobre). No celular ele vira vertical.
- Com movimento reduzido, radar, cursor, corrente nas trilhas, LED, piscar da tela e respiração da Lumi ficam parados.

## Arte em pixel art (dezembro de 2026)

A oficina, o balcão e a Lumi são as imagens em pixel art enviadas pelo Marcelo, usadas como estão, sem redesenho:

- `static/img/oficina/cena.webp`: a oficina (parede de tijolos verdes, janela com a van, pegboard, placa "Oficina da Lumi"). Mesmo formato 4:3 da cena antiga, então todas as posições em % continuam valendo.
- `static/img/oficina/frente.webp`: o balcão NEXO com o circuito de cobre, com fundo transparente, na frente da Lumi.
- `static/img/lumi/lumi.webp` (e `lumi-400.webp`, `lumi-rosto.webp`): a Lumi, na mesma proporção 200×270 do desenho antigo.
- `parede.webp` e `chao.webp`: recortes da própria cena que se repetem sem emenda. Preenchem as sobras da tela larga (alinhados aos tijolos da imagem) e o fundo do rastreio.
- O humor da Lumi agora muda a imagem inteira: respira devagar (ocioso), pisca a luz (pensando), inclina (escrevendo), acende e dá um pulinho (feliz), apaga em cinza (pausada).
- Os ícones do app são a Lumi em pixel art sobre os tijolos (`python manage.py gerar_icones`).
- O painel de conversa, a tela holográfica, o terminal de rastreio e o balão continuam em HTML por cima da arte.

## App da Lumi (PWA)

O app é a Oficina em cada aparelho: a cena é uma arte só, e cada tamanho de tela escolhe o enquadramento, sem redesenho.

- **Celular em pé**: recorte da bancada (`--z`, `--fx`, `--fy` no `.cena`), com a Lumi e o terminal de rastreio no centro. Com a gaveta do pedido aberta, o recorte encolhe e aproxima o rosto da Lumi.
- **Gaveta do pedido**: a tela holográfica no celular. Alça com nome, itens e total; o corpo abre só na revisão e recolhe depois da confirmação. O botão **Confirmar pedido** existe só na tela holográfica, nunca repetido nas respostas rápidas.
- **Tablet em pé**: cena inteira em cima, com balão e tela holográfica; conversa embaixo. **Celular deitado**: cena e conversa lado a lado, revisão na gaveta.
- **Barra do app**: quatro destinos (Oficina, Loja, Rastreio, Carrinho), borda superior de 3 px em `tinta`, item atual em cobre com um traço de 3 px no topo. Na loja, só aparece com o app instalado.
- **Ícone**: a Lumi chapada (vidro creme, rosca de cobre, sorriso de filamento) sobre o verde da placa, com trilhas ao fundo. A versão maskable mantém tudo dentro de 80%.
- **Sem conexão**: a Lumi apagada (humor `pausada`) no monitor de rastreio.
- Textos dentro da arte que precisam caber num objeto desenhado (o "RASTREIO_" do terminal) usam `cqw` da cena, não o piso de 13 px, para não vazar quando a cena fica pequena.

## Do's and Don'ts

- Não faça: texto em degradê, brilho radial atrás da abertura, faixa lateral nas mensagens, "✓" em texto como ícone (use o ponto de solda), roxo.
- Observação: as classes `btn-roxo` e `selo roxo` mantêm o nome antigo, mas renderizam em cobre.
