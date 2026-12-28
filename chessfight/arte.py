"""Materiais, peças e sombras. Tudo é desenhado uma vez e reaproveitado."""

import io
import math
import random
import sys
from functools import lru_cache
from pathlib import Path

import chess
import chess.svg
import pygame

from . import temas

RECURSOS = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent)) / "recursos"


def _madeira(cor, sorte):
    larg, alt = 256, 512
    ondas = [
        (sorte.uniform(0.03, 0.09), sorte.uniform(0, 6.3), 9),
        (sorte.uniform(0.15, 0.35), sorte.uniform(0, 6.3), 3.5),
        (sorte.uniform(0.6, 1.1), sorte.uniform(0, 6.3), 2.2),
    ]
    desvio = [
        (sorte.uniform(0.008, 0.02), sorte.uniform(0, 6.3), 7),
        (sorte.uniform(0.03, 0.05), sorte.uniform(0, 6.3), 2),
    ]
    grao = [sorte.uniform(-4, 4) for _ in range(larg * 2)]
    dados = bytearray()
    for y in range(alt):
        curva = sum(a * math.sin(y * f + p) for f, p, a in desvio)
        for x in range(larg):
            u = x + curva
            v = sum(a * math.sin(u * f + p) for f, p, a in ondas) + grao[int(u * 1.7) % len(grao)]
            v += sorte.random() * 5 - 2.5
            dados += bytes(min(255, max(0, int(c + v * (0.6 + c / 400)))) for c in cor)
    return pygame.image.frombuffer(bytes(dados), (larg, alt), "RGB").copy()


def _ruido(largura, altura, sorte, forca):
    img = pygame.Surface((largura, altura))
    for x in range(largura):
        for y in range(altura):
            v = 128 + sorte.randint(-forca, forca)
            img.set_at((x, y), (v, v, v))
    return img


def _manchar(base, ruido):
    """Clareia e escurece a base conforme o ruído (128 não muda nada)."""
    ruido = pygame.transform.smoothscale(ruido, base.get_size())
    claro, escuro = ruido.copy(), pygame.Surface(base.get_size())
    claro.fill((128, 128, 128), special_flags=pygame.BLEND_RGB_SUB)
    escuro.fill((128, 128, 128))
    escuro.blit(ruido, (0, 0), special_flags=pygame.BLEND_RGB_SUB)
    base.blit(claro, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    base.blit(escuro, (0, 0), special_flags=pygame.BLEND_RGB_SUB)


def _marmore(cor, sorte):
    img = pygame.Surface((512, 512))
    img.fill(cor)
    _manchar(img, _ruido(9, 9, sorte, 22))
    _manchar(img, _ruido(40, 40, sorte, 9))
    veios = pygame.Surface((512, 512), pygame.SRCALPHA)
    claro = sum(cor) < 420
    tinta = (235, 232, 224) if claro else (74, 70, 72)
    for _ in range(26):
        x, y, rumo = sorte.uniform(0, 512), sorte.uniform(0, 512), sorte.uniform(0, 6.3)
        alfa = sorte.randint(35, 110)
        for _ in range(sorte.randint(30, 90)):
            rumo += sorte.uniform(-0.55, 0.55)
            novo = x + math.cos(rumo) * 9, y + math.sin(rumo) * 9
            pygame.draw.line(veios, (*tinta, alfa), (x, y), novo, sorte.choice((1, 1, 2, 3)))
            x, y = novo
    img.blit(pygame.transform.gaussian_blur(veios, 2), (0, 0))
    return img


def _metal(cor, sorte):
    img = pygame.Surface((512, 512))
    for y in range(512):
        brilho = 30 * math.sin(y / 512 * math.pi * 3) + sorte.uniform(-16, 16)
        pygame.draw.line(img, [min(255, max(0, int(c + brilho))) for c in cor], (0, y), (511, y))
    return img


def _couro(cor, sorte):
    img = pygame.Surface((512, 512))
    img.fill(cor)
    _manchar(img, _ruido(12, 12, sorte, 12))
    _manchar(img, _ruido(170, 170, sorte, 12))
    return img


def _feltro(cor, sorte):
    img = pygame.Surface((512, 512))
    img.fill(cor)
    _manchar(img, _ruido(256, 256, sorte, 5))
    return img


def _liso(cor, sorte):
    img = pygame.Surface((512, 512))
    img.fill(cor)
    _manchar(img, _ruido(128, 128, sorte, 3))
    return img


@lru_cache(maxsize=64)
def textura(material, cor, semente=1):
    criar = {
        "madeira": _madeira,
        "marmore": _marmore,
        "metal": _metal,
        "couro": _couro,
        "feltro": _feltro,
        "liso": _liso,
    }[material]
    return criar(cor, random.Random(semente))


def _classica(p, estilo, tamanho):
    """Desenho clássico (Cburnett) com as cores do estilo."""
    luz, meio, escuro, contorno = estilo.brancas if p.color else estilo.pretas
    svg = chess.svg.piece(p)
    if p.color:
        trocas = [
            ('fill="#fff"', 'fill="url(#v)"'),
            ("fill:#ffffff", "fill:url(#v)"),
            ("#000000", contorno),
            ('stroke="#000"', f'stroke="{contorno}"'),
        ]
    else:
        detalhe = "#ececec" if contorno == "#000000" else "#e6dccb"
        trocas = [
            ('fill="#000"', 'fill="url(#v)"'),
            ("fill:#000000", "fill:url(#v)"),
            ('stroke="#000"', f'stroke="{contorno}"'),
            ("#000000", contorno),
            ('stroke="#fff"', f'stroke="{detalhe}"'),
            ("#ececec", detalhe),
        ]
    for antes, depois in trocas:
        svg = svg.replace(antes, depois)
    degrade = (
        f'<defs><linearGradient id="v" x1="0%" y1="0%" x2="100%" y2="35%"><stop offset="0" stop-color="{luz}"/>'
        f'<stop offset="0.45" stop-color="{meio}"/><stop offset="1" stop-color="{escuro}"/></linearGradient></defs>'
    )
    corte = svg.index(">") + 1
    return pygame.image.load_sized_svg(io.BytesIO((svg[:corte] + degrade + svg[corte:]).encode()), (tamanho, tamanho))


@lru_cache(maxsize=512)
def peca(estilo, simbolo, tamanho):
    conjunto = temas.PECAS[estilo % len(temas.PECAS)]
    p = chess.Piece.from_symbol(simbolo)
    if not conjunto.pasta:
        return _classica(p, conjunto, tamanho)
    nome = ("w" if p.color else "b") + p.symbol().upper()
    return pygame.image.load_sized_svg(str(RECURSOS / "pecas" / conjunto.pasta / f"{nome}.svg"), (tamanho, tamanho))


@lru_cache(maxsize=512)
def sombra(estilo, simbolo, tamanho, raio):
    """Silhueta borrada da peça, `2 * raio` maior em cada lado."""
    silhueta = pygame.mask.from_surface(peca(estilo, simbolo, tamanho), 60)
    silhueta = silhueta.to_surface(setcolor=(12, 7, 3, 120), unsetcolor=(0, 0, 0, 0))
    base = pygame.Surface((tamanho + 4 * raio, tamanho + 4 * raio), pygame.SRCALPHA)
    base.blit(silhueta, (2 * raio, 2 * raio))
    return pygame.transform.gaussian_blur(base, max(1, raio))


@lru_cache(maxsize=64)
def sombra_no_chao(largura):
    """Mancha oval sob uma peça em pé."""
    img = pygame.Surface((max(4, largura), max(3, int(largura * 0.42))), pygame.SRCALPHA)
    pygame.draw.ellipse(img, (10, 6, 2, 110), img.get_rect().inflate(-largura // 5, -largura // 10))
    return pygame.transform.gaussian_blur(img, max(1, largura // 14))
