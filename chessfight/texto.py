"""Fontes do Windows e escrita na tela."""

import os
from functools import lru_cache

import pygame

ARQUIVOS = {
    (False, False): "segoeui.ttf",
    (True, False): "seguisb.ttf",
    (False, True): "georgia.ttf",
    (True, True): "georgiab.ttf",
}


@lru_cache(maxsize=128)
def fonte(tamanho, forte=False, titulo=False):
    caminho = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts", ARQUIVOS[forte, titulo])
    return pygame.font.Font(caminho if os.path.exists(caminho) else None, max(6, tamanho))


def escrever(tela, escrito, tamanho, cor, forte=False, titulo=False, **ancora):
    img = fonte(tamanho, forte, titulo).render(escrito, True, cor)
    area = img.get_rect(**ancora)
    tela.blit(img, area)
    return area
