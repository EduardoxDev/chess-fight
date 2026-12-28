import os
import sys
from pathlib import Path

os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import chess
import pygame
import pytest


@pytest.fixture(autouse=True)
def dados_isolados(tmp_path, monkeypatch):
    """Nenhum teste toca nos dados de verdade do jogador."""
    monkeypatch.setenv("CHESSFIGHT_DADOS", str(tmp_path / "dados"))


class Mesa:
    """Usa o jogo como um jogador faria, sem abrir janela."""

    def __init__(self, app):
        self.app = app
        self.superficie = pygame.Surface((1440, 900))

    @property
    def tela(self):
        return self.app.tela

    def desenhar(self):
        self.app.quadro(self.superficie, (-1, -1))

    def clicar(self, casa):
        self.desenhar()
        ponto = self.tela.visao.centro(chess.parse_square(casa))
        for tipo in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            self.tela.evento(pygame.event.Event(tipo, button=1, pos=ponto))
        self.tela.animacao = None
        self.desenhar()

    def lance(self, de, para):
        self.clicar(de)
        self.clicar(para)


@pytest.fixture
def mesa():
    from chessfight.app import App
    from chessfight.texto import fonte

    m = Mesa(App())
    m.desenhar()
    yield m
    pygame.quit()
    fonte.cache_clear()  # as fontes não sobrevivem ao quit
