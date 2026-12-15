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

## Do's and Don'ts

- Não faça: texto em degradê, brilho radial atrás da abertura, faixa lateral nas mensagens, "✓" em texto como ícone (use o ponto de solda), roxo.
- Observação: as classes `btn-roxo` e `selo roxo` mantêm o nome antigo, mas renderizam em cobre.
