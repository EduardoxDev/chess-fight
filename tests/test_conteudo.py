import chess
import pytest

from chessfight import temas
from chessfight.arte import RECURSOS, peca
from chessfight.classicas import CLASSICAS
from chessfight.problemas import forca_mate, solucoes
from chessfight.telas.desafios import carregar


@pytest.mark.parametrize("classica", CLASSICAS, ids=[c.nome for c in CLASSICAS])
def test_partida_classica_e_legal_e_termina_em_mate(classica):
    t = chess.Board()
    for lance in classica.lances.split():
        t.push_san(lance)
    assert t.is_checkmate()


@pytest.mark.parametrize("desafio", carregar(), ids=lambda d: d["fen"].split()[0])
def test_desafio_tem_solucao_unica(desafio):
    t = chess.Board(desafio["fen"])
    assert t.is_valid() and t.turn == chess.WHITE
    assert len(solucoes(t, desafio["lances"])) == 1
    if desafio["lances"] == 2:
        assert not forca_mate(t, 1)


@pytest.mark.parametrize("estilo", range(len(temas.PECAS)), ids=[p.nome for p in temas.PECAS])
def test_todo_conjunto_de_pecas_carrega(mesa, estilo):
    for simbolo in "KQRBNPkqrbnp":
        assert peca(estilo, simbolo, 64).get_bounding_rect().w > 10


def test_conjuntos_prontos_apontam_para_itens_que_existem():
    for _, tabuleiro, moldura, pecas, fundo in temas.CONJUNTOS:
        assert temas.TABULEIROS[tabuleiro] and temas.MOLDURAS[moldura] and temas.PECAS[pecas] and fundo in temas.FUNDOS


def test_recursos_das_pecas_existem():
    for conjunto in temas.PECAS:
        if conjunto.pasta:
            assert len(list((RECURSOS / "pecas" / conjunto.pasta).glob("*.svg"))) == 12
