"""Gera `recursos/desafios.json` a partir de partidas sorteadas.

Só entra posição com mate provado, uma única primeira jogada e brancas na vez.
"""

import json
import random
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import chess

from chessfight import motor
from chessfight.problemas import forca_mate, solucoes

QUANTOS = 12


def partida_sorteada(sorte):
    """Joga aleatoriamente, mas aproveita capturas, e devolve cada posição."""
    t = chess.Board()
    while not t.is_game_over() and t.fullmove_number < 60:
        jogadas = list(t.legal_moves)
        capturas = [j for j in jogadas if t.is_capture(j)]
        t.push(sorte.choice(capturas if capturas and sorte.random() < 0.6 else jogadas))
        yield t.copy(stack=False)


def vantagem(t):
    return sum(motor.VALOR[p.piece_type] * (1 if p.color == t.turn else -1) for p in t.piece_map().values())


def serve(t, lances):
    if t.turn != chess.WHITE or t.is_check() or not 8 <= len(t.piece_map()) <= 22:
        return False
    # com vantagem enorme o mate não tem graça
    if abs(vantagem(t)) > 700:
        return False
    if lances == 2 and forca_mate(t, 1):
        return False
    return len(solucoes(t, lances)) == 1


def main():
    sorte = random.Random(2026)
    achados = {1: [], 2: []}
    tentativas = 0
    while any(len(v) < QUANTOS for v in achados.values()):
        for t in partida_sorteada(sorte):
            tentativas += 1
            for lances, lista in achados.items():
                # o mate em 2 é caro de procurar: só onde o rei preto está apertado
                if lances == 2 and (
                    tentativas % 3 or sum(1 for _ in t.attacks(t.king(False)) if t.color_at(_) is None) > 3
                ):
                    continue
                if len(lista) < QUANTOS and serve(t, lances):
                    lista.append(t.fen())
                    print(f"mate em {lances}: {len(lista)}/{QUANTOS}", flush=True)
                    break
            else:
                continue
            break  # uma posição por partida
    dados = [{"lances": lances, "fen": fen} for lances, lista in achados.items() for fen in lista]
    (RAIZ / "recursos" / "desafios.json").write_text(json.dumps(dados, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
