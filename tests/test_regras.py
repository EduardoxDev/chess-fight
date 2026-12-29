"""As regras do xadrez, conferidas pela mesma classe que o jogo usa, e a contagem de lances (perft)."""

import chess
import pytest

from chessfight.partida import Partida

# posições de referência da contagem de lances (chessprogramming.org/Perft_Results)
PERFT = {
    "inicial": (chess.STARTING_FEN, [20, 400, 8902, 197281]),
    "kiwipete": ("r3k2r/p1ppqpb1/bn2pnp1/3PN3/1p2P3/2N2Q1p/PPPBBPPP/R3K2R w KQkq - 0 1", [48, 2039, 97862]),
    "final de torre": ("8/2p5/3p4/KP5r/1R3p1k/8/4P1P1/8 w - - 0 1", [14, 191, 2812, 43238]),
    "promocoes": ("r3k2r/Pppp1ppp/1b3nbN/nP6/BBP1P3/q4N2/Pp1P2PP/R2Q1RK1 w kq - 0 1", [6, 264, 9467]),
    "posicao 5": ("rnbq1k1r/pp1Pbppp/2p5/8/2B5/8/PPP1NnPP/RNBQK2R w KQ - 1 8", [44, 1486, 62379]),
}


def perft(t, profundidade):
    if profundidade == 1:
        return t.legal_moves.count()
    total = 0
    for j in t.legal_moves:
        t.push(j)
        total += perft(t, profundidade - 1)
        t.pop()
    return total


@pytest.mark.parametrize("nome", PERFT)
def test_contagem_de_lances(nome):
    fen, esperado = PERFT[nome]
    assert [perft(chess.Board(fen), p + 1) for p in range(len(esperado))] == esperado


def partida(fen=None, *lances):
    p = Partida(contra_computador=False, fen=fen)
    for lance in lances:
        p.jogar(p.t.parse_san(lance))
    return p


def pode(p, uci):
    return chess.Move.from_uci(uci) in p.t.legal_moves


ROQUE = "r3k2r/8/8/8/8/8/8/R3K2R w KQkq - 0 1"


@pytest.mark.parametrize("uci, torre", [("e1g1", chess.F1), ("e1c1", chess.D1)])
def test_roque_move_rei_e_torre(uci, torre):
    p = partida(ROQUE)
    p.jogar(chess.Move.from_uci(uci))
    assert p.t.piece_at(torre) == chess.Piece(chess.ROOK, chess.WHITE)
    assert p.notas in (["O-O"], ["O-O-O"])


@pytest.mark.parametrize(
    "fen",
    [
        "4k3/8/8/8/8/8/4r3/R3K2R w KQ - 0 1",  # o rei está em xeque
        "4k3/8/8/8/8/8/5r2/4K2R w K - 0 1",  # passaria por casa atacada
        "4k3/8/8/8/8/8/6r1/4K2R w K - 0 1",  # terminaria em xeque
        "4k3/8/8/8/8/8/8/4KB1R w K - 0 1",  # tem peça no caminho
        "4k3/8/8/8/8/8/8/4K2R w - - 0 1",  # rei ou torre já se mexeram
    ],
)
def test_roque_proibido(fen):
    assert not pode(partida(fen), "e1g1")


def test_roque_perdido_depois_de_o_rei_ir_e_voltar():
    p = partida(ROQUE, "Kf1", "Kf8", "Ke1", "Ke8")
    assert not pode(p, "e1g1") and not pode(p, "e1c1")


def test_en_passant_so_no_lance_seguinte():
    p = partida(None, "e4", "a6", "e5", "d5")
    assert pode(p, "e5d6")
    p.jogar(p.t.parse_uci("e5d6"))
    assert p.t.piece_at(chess.D5) is None and p.capturadas(chess.WHITE, 5) == [chess.Piece(chess.PAWN, chess.BLACK)]
    assert not pode(partida(None, "e4", "a6", "e5", "d5", "h3", "h6"), "e5d6")


@pytest.mark.parametrize("peca", "qrbn")
def test_promocao_para_cada_peca(peca):
    p = partida("8/P6k/8/8/8/8/7K/8 w - - 0 1")
    p.jogar(p.t.parse_uci("a7a8" + peca))
    assert p.t.piece_at(chess.A8).symbol() == peca.upper()


def test_xeque_so_permite_lances_que_salvam_o_rei():
    p = partida("4k3/8/8/8/8/8/4r3/R3K3 w - - 0 1")
    assert p.t.is_check() and p.fim() is None
    for j in p.t.legal_moves:
        assert j.from_square == chess.E1


@pytest.mark.parametrize(
    "fen, detalhe",
    [
        ("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1", "Rei afogado"),
        ("4k3/8/8/8/8/8/8/4K3 w - - 0 1", "Sem peças para dar mate"),
        ("4k3/8/8/8/8/8/8/3BK3 w - - 0 1", "Sem peças para dar mate"),
        ("4k3/8/8/8/8/8/8/3NK3 w - - 0 1", "Sem peças para dar mate"),
    ],
)
def test_empates_pela_posicao(fen, detalhe):
    assert partida(fen).fim() == ("Empate", detalhe, None)


def test_torre_sozinha_ainda_da_mate():
    assert partida("4k3/8/8/8/8/8/8/R3K3 w - - 0 1").fim() is None


def test_mate_vence_o_limite_de_50_lances():
    p = partida("6k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - 99 80", "Rd8#")
    assert p.fim() == ("Xeque-mate", "As brancas venceram", chess.WHITE)
