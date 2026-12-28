import chess

from chessfight import ajustes
from chessfight.partida import HISTORICO, Partida


def jogar(p, *lances):
    for lance in lances:
        p.jogar(p.t.parse_san(lance))


def test_anotacao_em_portugues():
    p = Partida()
    jogar(p, "e4", "d5", "exd5", "Qxd5", "Nc3")
    assert p.notas == ["e4", "d5", "exd5", "Dxd5", "Cc3"]


def test_salva_e_continua():
    p = Partida(nivel=3, relogio=3, nomes=("Ana", ""))
    jogar(p, "e4", "e5")
    p.guardar()
    volta = Partida.salva()
    assert volta.notas == p.notas and volta.nivel == 3 and volta.tempo == p.tempo


def test_xadrez960_salva_a_posicao_sorteada():
    fen = chess.Board.from_chess960_pos(7).fen()
    p = Partida(fen=fen, chess960=True)
    jogar(p, "e4")
    p.guardar()
    volta = Partida.salva()
    assert volta.t.chess960 and volta.t.root().fen() == p.t.root().fen()


def test_partida_salva_corrompida_e_ignorada():
    ajustes.gravar("partida.json", {"jogadas": "lixo"})
    assert Partida.salva() is None


def test_tempo_esgotado():
    p = Partida(relogio=1)
    jogar(p, "e4")
    p.correr_relogio(61_000)
    assert p.fim()[0] == "Tempo esgotado" and p.fim()[2] == chess.WHITE


def test_mate_historico_e_pgn(tmp_path):
    p = Partida(contra_computador=False)
    jogar(p, "f3", "e5", "g4", "Qh4#")
    assert p.fim() == ("Xeque-mate", "As pretas venceram", chess.BLACK)
    p.registrar()
    assert ajustes.ler(HISTORICO, [])[0]["detalhe"] == "As pretas venceram"
    assert '[Result "0-1"]' in p.exportar_pgn(tmp_path).read_text(encoding="utf-8")


def test_desfazer_contra_o_computador_volta_a_sua_vez():
    p = Partida()
    jogar(p, "e4", "e5")
    p.desfazer()
    assert p.notas == [] and p.t.turn == chess.WHITE
