import chess
import pytest

from chessfight import motor, temas


def test_acha_mate_em_um():
    t = chess.Board("6k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - 0 1")
    assert motor.escolher(t) == chess.Move.from_uci("d1d8")


def test_captura_dama_de_graca():
    t = chess.Board("4k3/8/8/3q4/8/8/3R4/4K3 w - - 0 1")
    assert motor.escolher(t) == chess.Move.from_uci("d2d5")


@pytest.mark.parametrize("nivel", temas.NIVEIS, ids=[n[0] for n in temas.NIVEIS])
def test_todo_nivel_joga_lance_legal_sem_mexer_no_tabuleiro(nivel):
    t = chess.Board()
    assert motor.escolher(t, *nivel[1:]) in t.legal_moves
    assert t.fen() == chess.STARTING_FEN


def test_avaliacao_e_do_ponto_de_vista_das_brancas():
    sem_dama_preta = chess.Board("rnb1kbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR b KQkq - 0 1")
    assert motor.avaliar(sem_dama_preta) > 700
