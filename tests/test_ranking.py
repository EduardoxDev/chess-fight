"""Rank, rate e as partidas que valem pontos."""

import chess
import pygame
import pytest

from chessfight import ajustes, ranking
from chessfight.partida import RANQUEADA, Partida
from chessfight.telas.competir import Competir, contagem
from chessfight.telas.jogo import Jogo


def tecla(mesa, key):
    mesa.tela.evento(pygame.event.Event(pygame.KEYDOWN, key=key))


@pytest.mark.parametrize(
    "pontos, nome",
    [(100, "Peão"), (899, "Peão"), (900, "Cavalo"), (1100, "Bispo"), (1300, "Torre"), (1500, "Dama"), (2400, "Rei")],
)
def test_cada_faixa_de_pontos_tem_o_seu_rank(pontos, nome):
    assert ranking.rank(pontos).nome == nome


def test_vencer_alguem_igual_sobe_e_perder_desce():
    assert ranking.novos_pontos(800, 800, 1, jogos=20) == 812
    assert ranking.novos_pontos(800, 800, 0, jogos=20) == 788
    assert ranking.novos_pontos(800, 800, 0.5, jogos=20) == 800
    # nas primeiras partidas os pontos andam mais, para achar o nível logo
    assert ranking.novos_pontos(800, 800, 1, jogos=0) == 820
    assert ranking.novos_pontos(800, 1200, 1, jogos=20) > ranking.novos_pontos(800, 800, 1, jogos=20)
    assert ranking.novos_pontos(100, 100, 0, jogos=0) == 100  # há um piso


def test_o_computador_fica_mais_forte_conforme_os_pontos():
    fraco, medio, forte = (ranking.forca(p) for p in (400, 1200, 1900))
    assert fraco[0] <= medio[0] < forte[0]  # profundidade
    assert fraco[2] > medio[2] > forte[2] == 0  # erro


def test_ranqueada_usa_o_rank_e_normal_usa_o_rate():
    ranking.gravar("Ana", rank=1400, rate=900)
    assert abs(ranking.nova_partida("ranqueada", "Ana").forca - 1400) <= ranking.FOLGA
    ajustes.gravar(RANQUEADA, {})
    assert abs(ranking.nova_partida("normal", "Ana").forca - 900) <= ranking.FOLGA


def test_so_a_ranqueada_mexe_no_rank():
    for modo, campo, outro in (("ranqueada", "rank", "rate"), ("normal", "rate", "rank")):
        antes = ranking.perfil("Ana")
        p = ranking.nova_partida(modo, "Ana")
        p.desistir()
        antes_e_depois = ranking.registrar(p)["Ana"]
        depois = ranking.perfil("Ana")
        assert depois[campo] < antes[campo] and depois[outro] == antes[outro]
        assert antes_e_depois == (antes[campo], depois[campo])
        ajustes.gravar(RANQUEADA, {})


def test_duas_pessoas_trocam_os_pontos_e_o_adversario_sugerido_e_o_mais_proximo():
    ranking.gravar("Ana", rank=1000)
    ranking.gravar("Bia", rank=1500)
    ranking.gravar("Caio", rank=1050)
    assert ranking.sugeridos("Ana", "ranqueada") == ["Caio", "Bia"]
    p = ranking.nova_partida("ranqueada", "Ana", "Caio")
    assert not p.contra_computador and set(p.nomes) == {"Ana", "Caio"}
    for lance in ["f3", "e5", "g4", "Qh4#"]:
        p.jogar(p.t.parse_san(lance))
    ranking.registrar(p)
    vencedor, perdedor = p.nomes[1], p.nomes[0]
    assert ranking.perfil(vencedor)["rank"] > {"Ana": 1000, "Caio": 1050}[vencedor]
    assert ranking.perfil(perdedor)["rank"] < {"Ana": 1000, "Caio": 1050}[perdedor]


def test_arquivo_de_ranking_estragado_nao_derruba():
    ajustes.gravar(ranking.ARQUIVO, {"perfis": {"Ana": "lixo"}})
    assert ranking.perfil("Ana")["rank"] == ranking.INICIAL
    ajustes.gravar(ranking.ARQUIVO, [1])
    assert ranking.nomes() == []


def test_partida_valendo_e_salva_a_parte_e_continua_igual():
    p = ranking.nova_partida("ranqueada", "Ana")
    casual = Partida()
    casual.jogar(casual.t.parse_san("e4"))
    casual.guardar()
    volta = Partida.salva(RANQUEADA)
    assert (volta.modo, volta.forca, volta.nomes, volta.humano) == ("ranqueada", p.forca, p.nomes, p.humano)
    assert Partida.salva().modo == "" and Partida.salva().notas == ["e4"]


def test_partida_valendo_nao_tem_dica_desfazer_nem_ajuda(mesa):
    mesa.app.ajustes.barra_vantagem = mesa.app.ajustes.avisar_perigo = True
    p = ranking.nova_partida("ranqueada", "Ana", "Bia")
    mesa.app.jogar(p)
    mesa.lance("e2", "e4")
    tecla(mesa, pygame.K_z)
    tecla(mesa, pygame.K_h)
    assert len(p.notas) == 1 and not mesa.tela.pensando
    assert not mesa.tela.ajuda_permitida()


def test_desistir_conta_uma_vez_e_libera_a_proxima(mesa):
    p = ranking.nova_partida("ranqueada", "Ana")
    mesa.app.jogar(p)
    mesa.tela.desistir()
    mesa.tela.desistir()
    mesa.tela.atualizar(20)
    assert ranking.perfil("Ana")["ranqueada"] == [0, 1, 0] and Partida.salva(RANQUEADA) is None
    assert mesa.app.ajustes.placar == {}  # o placar das partidas livres não muda
    mesa.desenhar()


def test_nao_da_para_trocar_de_adversario_no_meio(mesa):
    ranking.nova_partida("ranqueada", "Ana")
    mesa.app.ir("competir")
    assert isinstance(mesa.tela, Competir)
    antes = ajustes.ler(RANQUEADA, {})
    mesa.tela.jogar()
    assert isinstance(mesa.tela, Jogo) and ajustes.ler(RANQUEADA, {}) == antes


def test_tela_competir_comeca_cada_tipo_de_partida(mesa):
    for modo in ("ranqueada", "normal"):
        for pessoa in (False, True):
            ajustes.gravar(RANQUEADA, {})
            mesa.app.ir("competir")
            tela = mesa.tela
            tela.modo, tela.pessoa, tela.outro = modo, pessoa, "Bia"
            mesa.desenhar()
            tela.jogar()
            assert mesa.tela.p.modo == modo and mesa.tela.p.contra_computador != pessoa
            assert mesa.tela.p.relogio  # partida valendo sempre tem relógio
            mesa.desenhar()


def test_computador_valendo_responde(mesa):
    ranking.gravar("Ana", rank=400)
    p = ranking.nova_partida("ranqueada", "Ana")
    if p.humano == chess.WHITE:
        p.jogar(p.t.parse_san("e4"))
    mesa.app.jogar(p)
    lances = len(p.notas)
    limite = pygame.time.get_ticks() + 10_000
    while len(p.notas) == lances and pygame.time.get_ticks() < limite:
        mesa.tela.atualizar(20)
        pygame.time.wait(20)
    assert len(p.notas) == lances + 1


def test_contagem_de_partidas_fala_no_singular_quando_e_uma():
    assert contagem(1, 1, 1) == "1 vitória   1 derrota   1 empate"
    assert contagem(12, 0, 2) == "12 vitórias   0 derrotas   2 empates"
