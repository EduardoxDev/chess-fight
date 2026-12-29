import chess
import pygame
import pytest

from chessfight.partida import Partida
from chessfight.telas.desafios import Desafio, carregar
from chessfight.telas.jogo import Jogo
from chessfight.visao import Visao, VisaoPerspectiva


@pytest.mark.parametrize("classe", [Visao, VisaoPerspectiva])
@pytest.mark.parametrize("invertido", [False, True])
def test_clicar_no_centro_de_cada_casa_devolve_a_propria_casa(mesa, classe, invertido):
    v = classe(mesa.app.ajustes)
    v.invertido = invertido
    v.encaixar(pygame.Rect(50, 30, 720, 660))
    for casa in chess.SQUARES:
        assert v.casa_em(v.centro(casa)) == casa
    assert v.casa_em((0, 0)) is None


TELAS = "inicio nova configuracoes desafios desafio partidas aprender licao novidades competir online".split()


@pytest.mark.parametrize("nome", TELAS)
def test_toda_tela_desenha_em_varios_tamanhos(mesa, nome):
    mesa.app.ir(nome)
    for tamanho in [(900, 600), (1280, 800), (1920, 1080), (800, 900)]:
        mesa.superficie = pygame.Surface(tamanho)
        mesa.desenhar()


def test_todas_as_abas_das_configuracoes(mesa):
    mesa.app.ir("configuracoes")
    for aba in range(7):
        mesa.tela.aba = aba
        mesa.desenhar()


@pytest.mark.parametrize("visao", [0, 1])
def test_partida_por_cliques(mesa, visao):
    mesa.app.ajustes.visao = visao
    mesa.app.ajustes.barra_vantagem = True
    mesa.app.jogar(Partida(contra_computador=False))
    for de, para in [("f2", "f3"), ("e7", "e5"), ("g2", "g4"), ("d8", "h4")]:
        mesa.lance(de, para)
    assert mesa.tela.p.fim()[0] == "Xeque-mate"


def test_promocao_escolhendo_cavalo(mesa):
    p = Partida(contra_computador=False, fen="8/P6k/8/8/8/8/7K/8 w - - 0 1")
    mesa.app.jogar(p)
    mesa.lance("a7", "a8")
    area, _ = mesa.tela.opcoes_promocao[3]
    mesa.tela.evento(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=area.center))
    assert p.t.piece_type_at(chess.A8) == chess.KNIGHT


def test_computador_responde_e_desistir_conta_no_placar(mesa):
    mesa.app.jogar(Partida(nivel=0, humano=chess.BLACK))
    limite = pygame.time.get_ticks() + 10_000
    while not mesa.tela.p.notas and pygame.time.get_ticks() < limite:
        mesa.tela.atualizar(20)
        pygame.time.wait(20)
    assert len(mesa.tela.p.notas) == 1
    mesa.tela.desistir()
    mesa.tela.desistir()  # a primeira só pede confirmação
    mesa.tela.atualizar(20)
    assert mesa.app.ajustes.placar["0"] == [0, 1, 0]


def test_resolver_desafio(mesa):
    from chessfight.problemas import solucoes

    mesa.app.ir("desafio", indice=0)
    tela = mesa.tela
    assert isinstance(tela, Desafio)
    certa = solucoes(tela.t, 1)[0]
    mesa.lance(chess.square_name(certa.from_square), chess.square_name(certa.to_square))
    assert tela.t.is_checkmate() and carregar()[0]["fen"] in mesa.app.ajustes.resolvidos


def test_assistir_partida_ate_o_fim_e_ver_as_suas(mesa):
    p = Partida(contra_computador=False)
    for lance in ["f3", "e5", "g4", "Qh4#"]:
        p.jogar(p.t.parse_san(lance))
    p.registrar()
    mesa.app.ir("partidas")
    mesa.tela.ver(999)
    assert mesa.tela.t.is_checkmate()
    mesa.tela.trocar_aba(1)
    mesa.tela.ver(999)
    mesa.desenhar()
    assert mesa.tela.t.is_checkmate()


def test_menu_pelo_teclado(mesa):
    for tecla in (pygame.K_DOWN, pygame.K_RETURN):
        mesa.tela.evento(pygame.event.Event(pygame.KEYDOWN, key=tecla))
    assert type(mesa.tela).__name__ == "Online"  # o item depois de "Nova partida"


def test_partida_salva_aparece_no_menu(mesa):
    p = Partida()
    p.jogar(p.t.parse_san("e4"))
    p.guardar()
    mesa.app.ir("inicio")
    mesa.tela.itens[0][1]()
    assert isinstance(mesa.tela, Jogo) and mesa.tela.p.notas == ["e4"]
