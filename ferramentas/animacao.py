"""Gera `docs/demo.gif`: o menu com a partida da Ópera sendo jogada. Precisa do ffmpeg."""

import os
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
os.environ["SDL_VIDEODRIVER"] = os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["CHESSFIGHT_DADOS"] = tempfile.mkdtemp()
sys.path.insert(0, str(RAIZ))

import pygame

from chessfight.app import App

app = App()
app.ajustes.fundo, app.ajustes.transicoes = "escuro", False
tela = pygame.Surface((1280, 800))
pasta = Path(tempfile.mkdtemp())
roteiro = []


def quadro(segundos):
    app.quadro(tela, (-1, -1))
    nome = pasta / f"{len(roteiro):04}.png"
    pygame.image.save(tela, nome)
    roteiro.append(f"file '{nome.as_posix()}'\nduration {segundos}")


app.quadro(tela, (-1, -1))
inicio = app.tela
quadro(1.2)
for lance in inicio.lances:
    inicio.t.push_san(lance)
    inicio.feitos += 1
    for ms in (80, 160, 240):  # o salto da peça
        inicio.relogio = ms
        quadro(0.08)
    inicio.relogio = 1000
    quadro(0.45)
quadro(3)

lista = pasta / "roteiro.txt"
lista.write_text("\n".join(roteiro), encoding="utf-8")
filtro = "fps=12,scale=880:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse=dither=bayer"
subprocess.run(
    ["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lista), "-vf", filtro,
     str(RAIZ / "docs" / "demo.gif")],
    check=True,
)  # fmt: skip
print("docs/demo.gif pronto")
