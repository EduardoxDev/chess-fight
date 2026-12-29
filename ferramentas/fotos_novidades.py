"""Gera as imagens da tela Novidades em `recursos/novidades/`, desenhadas pelo próprio jogo."""

import os
import sys
import tempfile
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["CHESSFIGHT_DADOS"] = tempfile.mkdtemp()
sys.path.insert(0, str(RAIZ))

import chess
import pygame

from chessfight import licoes, ranking
from chessfight.app import App
from chessfight.online.cliente import Conexao
from chessfight.partida import Partida
from chessfight.telas.jogo_online import JogoOnline

app = App()
app.ajustes.fundo, app.ajustes.transicoes, app.ajustes.animacao = "escuro", False, 0
tela = pygame.Surface((1280, 800))
pasta = RAIZ / "recursos" / "novidades"
pasta.mkdir(exist_ok=True)


def foto(nome):
    app.quadro(tela, (-1, -1))
    pygame.image.save(pygame.transform.smoothscale(tela, (856, 535)), pasta / nome)


for ident in ("tabuleiro", "torre", "bispo", "dama", "rei"):
    licoes.anotar(ident, concluida=True)
app.ir("aprender", nivel=0)
foto("aprender.png")

app.ir("licao", ident="garfo")
app.quadro(tela, (-1, -1))
app.tela.mover(app.tela.passo.aceitos[0])
foto("licao.png")

ranking.gravar("Você", rank=1140, rate=1020, ranqueada=[14, 9, 2])
app.ir("competir")
foto("competir.png")

app.ajustes.avisar_perigo = True
app.jogar(Partida(contra_computador=False))
app.quadro(tela, (-1, -1))
for lance in "e4 e5 Nf3 d6 Bc4 Bg4 Nc3 Nf6 d4 Nxe4".split():
    app.tela.jogar(app.tela.p.t.parse_san(lance), animar=False)
assert chess.E4 not in app.tela.p.t.piece_map() or app.tela.p.t.turn == chess.WHITE
foto("perigo.png")
# as telas do online com dados de exemplo, sem ligar em servidor nenhum
os.environ["CHESSFIGHT_SERVIDOR"] = "ws://127.0.0.1:9"
app.ajustes.avisar_perigo = False
partida = chess.Board()
for lance in "e4 e5 Nf3 Nc6 Bc4 Nf6".split():
    partida.push_san(lance)
estado = {
    "codigo": "K7A4CE",
    "voce": "w",
    "nomes": ["Ana", "Bia"],
    "partida": 1,
    "relogio": 4,
    "chess960": False,
    "fen": chess.STARTING_FEN,
    "lances": [j.uci() for j in partida.move_stack],
    "tempo": [552_000, 538_000],
    "fim": None,
    "conectado": [True, False],
    "saiu": [False, False],
    "volta_em": 161,
    "empate": None,
    "revanche": [False, False],
}
app.ir("online")
app.tela.esperando = {**estado, "nomes": ["Ana", ""], "lances": []}
app.tela.desde = time.monotonic()
foto("online.png")
app.mostrar(JogoOnline(app, Conexao("ws://127.0.0.1:9", {}), estado))
foto("online-partida.png")
print("imagens em recursos/novidades/")
