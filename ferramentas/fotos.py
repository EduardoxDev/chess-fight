"""Gera as capturas do README em `docs/`."""

import os
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["CHESSFIGHT_DADOS"] = tempfile.mkdtemp()
sys.path.insert(0, str(RAIZ))

import chess
import pygame

from chessfight.app import App
from chessfight.partida import Partida

app = App()
app.ajustes.fundo, app.ajustes.transicoes = "escuro", False
tela = pygame.Surface((1440, 900))


def foto(nome):
    app.quadro(tela, (-1, -1))
    pygame.image.save(tela, RAIZ / "docs" / f"{nome}.png")


def partida(**ajustes):
    for campo, valor in ajustes.items():
        setattr(app.ajustes, campo, valor)
    app.jogar(Partida(nomes=("Ana", ""), relogio=4))
    app.quadro(tela, (-1, -1))
    for lance in "e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6 d4 exd4 cxd4 Bb4+".split():
        app.tela.jogar(app.tela.p.t.parse_san(lance), animar=False)
    app.tela.p.tempo = {True: 512_000, False: 487_000}


(RAIZ / "docs").mkdir(exist_ok=True)
app.quadro(tela, (-1, -1))
for lance in app.tela.lances[:21]:
    app.tela.t.push_san(lance)
app.tela.feitos = 21
foto("menu")

partida(visao=0, barra_vantagem=True)
app.tela.escolhida = chess.C1
foto("partida")

partida(visao=1, barra_vantagem=False, tabuleiro=4, moldura=6, fundo="vinho")
foto("perspectiva")

app.ajustes.visao, app.ajustes.tabuleiro, app.ajustes.moldura, app.ajustes.fundo = 0, 0, 0, "escuro"
app.ir("configuracoes")
foto("configuracoes")
app.ir("desafios")
foto("desafios")
app.ir("partidas")
app.tela.ver(22)
app.tela.animado = 0
foto("partidas")
print("fotos em docs/")
