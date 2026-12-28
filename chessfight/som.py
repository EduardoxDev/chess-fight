"""Batidas das peças, sintetizadas na hora."""

import math
import random
from array import array

import pygame

# nome, frequência grave, frequência aguda, decaimento, ruído
BATIDAS = [("Madeira", 190, 520, 55, 0.35), ("Pedra", 420, 1350, 85, 0.5), ("Vidro", 880, 2400, 40, 0.08)]
VOLUMES = [0, 0.3, 0.65, 1.0]


def _onda(grave, aguda, decaimento, ruido, forca):
    sorte = random.Random(7)
    amostras = array("h")
    for i in range(int(22050 * 0.12)):
        t = i / 22050
        v = (
            math.sin(2 * math.pi * grave * t) * math.exp(-t * decaimento) * 0.55
            + math.sin(2 * math.pi * aguda * t) * math.exp(-t * decaimento * 1.6) * 0.25
            + (sorte.random() * 2 - 1) * math.exp(-t * 320) * ruido
        )
        amostras.append(int(max(-1, min(1, v * forca)) * 24000))
    return amostras.tobytes()


class Som:
    def __init__(self, ajustes):
        self.ajustes = ajustes
        self.prontos = {}

    def fim(self):
        """Três notas quando a partida termina."""
        if not pygame.mixer.get_init() or not self.ajustes.volume:
            return
        if "fim" not in self.prontos:
            amostras = array("h")
            for nota in (392, 494, 587):
                for i in range(int(22050 * 0.16)):
                    t = i / 22050
                    amostras.append(int(math.sin(2 * math.pi * nota * t) * math.exp(-t * 14) * 9000))
            self.prontos["fim"] = pygame.mixer.Sound(buffer=amostras.tobytes())
        self.prontos["fim"].set_volume(VOLUMES[self.ajustes.volume])
        self.prontos["fim"].play()

    def tocar(self, forte=False):
        if not pygame.mixer.get_init() or not self.ajustes.volume:
            return
        chave = self.ajustes.batida % len(BATIDAS), forte
        if chave not in self.prontos:
            _, grave, aguda, decaimento, ruido = BATIDAS[chave[0]]
            self.prontos[chave] = pygame.mixer.Sound(
                buffer=_onda(grave, aguda, decaimento, ruido, 1 if forte else 0.65)
            )
        som = self.prontos[chave]
        som.set_volume(VOLUMES[self.ajustes.volume])
        som.play()
