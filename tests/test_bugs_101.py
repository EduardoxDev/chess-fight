"""Um teste para cada bug consertado na 1.0.1."""

import threading
import time

import chess
import pygame

from chessfight import motor, temas
from chessfight.partida import Partida
from chessfight.visao import Visao

# posição 960 em que as brancas já podem rocar para os dois lados
ROQUE_960 = "1r2k2r/pppppppp/8/8/8/8/PPPPPPPP/1R2K2R w KQkq - 0 1"


def jogar(p, *lances):
    for lance in lances:
        p.jogar(p.t.parse_san(lance))


def tecla(mesa, key):
    mesa.tela.evento(pygame.event.Event(pygame.KEYDOWN, key=key))


# ---------- regras ----------
def test_50_lances_nao_encerra_antes_de_o_ultimo_lance_ser_feito():
    p = Partida(contra_computador=False, fen="6k1/5ppp/8/8/8/8/5PPP/3R2K1 w - - 99 80")
    assert p.fim() is None  # as brancas ainda têm um mate em 1
    jogar(p, "Rd8#")
    assert p.fim()[0] == "Xeque-mate"


def test_repeticao_so_vale_quando_a_posicao_aparece_pela_terceira_vez():
    p = Partida(contra_computador=False)
    jogar(p, "Nf3", "Nf6", "Ng1", "Ng8", "Nf3", "Nf6", "Ng1")
    assert p.fim() is None
    jogar(p, "Ng8")
    assert p.fim() == ("Empate", "A mesma posição apareceu três vezes", None)


def test_empate_por_50_lances_diz_o_motivo():
    p = Partida(contra_computador=False, fen="4k3/8/8/8/8/8/8/R3K3 w - - 99 80")
    jogar(p, "Ra2")
    assert p.fim() == ("Empate", "50 lances sem captura nem lance de peão", None)


# ---------- Xadrez960 ----------
def test_rever_partida_960_com_roque_nao_derruba_o_jogo(mesa):
    p = Partida(contra_computador=False, fen=ROQUE_960, chess960=True)
    p.jogar(chess.Move(chess.E1, chess.H1))  # rei pega a torre: roque curto
    p.desistir()
    p.registrar()
    mesa.app.ir("partidas")
    mesa.tela.trocar_aba(1)
    mesa.desenhar()  # monta o tabuleiro, senão a animação já teria acabado
    mesa.tela.ver(1, animar=True)
    mesa.desenhar()
    assert mesa.tela.t.piece_at(chess.G1).piece_type == chess.KING


def test_roque_960_tambem_aceita_clicar_na_casa_onde_o_rei_vai_parar(mesa):
    mesa.app.jogar(Partida(contra_computador=False, fen=ROQUE_960, chess960=True))
    mesa.lance("e1", "g1")
    t = mesa.tela.p.t
    assert t.piece_at(chess.G1).piece_type == chess.KING and t.piece_at(chess.F1).piece_type == chess.ROOK


# ---------- tela ----------
def test_tabuleiro_acompanha_quando_a_janela_muda_de_largura(mesa):
    v = Visao(mesa.app.ajustes)
    sup = pygame.Surface((1400, 800), pygame.SRCALPHA)
    v.encaixar(pygame.Rect(0, 0, 700, 700))
    v.fundo(sup)
    v.encaixar(pygame.Rect(600, 0, 700, 700))  # mesma altura, deslocado
    sup.fill((0, 0, 0, 0))
    v.fundo(sup)
    assert sup.get_at(v.retangulo(chess.H1).center).a == 255


def test_janela_tem_tamanho_minimo(mesa):
    assert tuple(pygame.Window.from_display_module().minimum_size) == (900, 600)


def test_capturas_nao_passam_por_cima_do_relogio(mesa):
    p = Partida(relogio=4, nomes=("W" * 18, ""))
    mesa.app.jogar(p)
    brancas = "qrrbbnnpppppppp"
    mesa.tela.p.capturadas = lambda cor, lance: [chess.Piece.from_symbol(s) for s in brancas] if cor else []
    faixas = []
    original = mesa.tela.peca_solta

    def anotar(estilo, simbolo, x, y, tam):
        faixas.append(x + tam)
        original(estilo, simbolo, x, y, tam)

    mesa.tela.peca_solta = anotar
    mesa.desenhar()
    assert max(faixas) + 40 <= 596  # sobra lugar para o "+39" antes do relógio


# ---------- partida ----------
def test_tempo_acabado_com_a_promocao_aberta_nao_deixa_jogar(mesa):
    p = Partida(contra_computador=False, relogio=1, fen="8/P6k/8/8/8/8/7K/8 w - - 0 1")
    jogar(p, "Kg2", "Kg7")
    mesa.app.jogar(p)
    mesa.lance("a7", "a8")
    area, _ = mesa.tela.opcoes_promocao[0]
    mesa.tela.atualizar(70_000)
    mesa.desenhar()
    mesa.tela.evento(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=area.center))
    assert len(p.notas) == 2 and p.fim()[0] != "Xeque-mate"
    assert mesa.tela.promovendo is None


def test_atalho_desfazer_nao_apaga_um_xeque_mate(mesa):
    p = Partida(contra_computador=False)
    mesa.app.jogar(p)
    jogar(p, "f3", "e5", "g4", "Qh4#")
    mesa.tela.atualizar(20)
    tecla(mesa, pygame.K_z)
    assert len(p.notas) == 4 and p.fim()[0] == "Xeque-mate"


def test_rever_lances_fecha_a_escolha_de_promocao(mesa):
    p = Partida(contra_computador=False, fen="8/P6k/8/8/8/8/7K/8 w - - 0 1")
    jogar(p, "Kg2", "Kg7")
    mesa.app.jogar(p)
    mesa.lance("a7", "a8")
    tecla(mesa, pygame.K_LEFT)
    assert mesa.tela.promovendo is None


def test_esc_na_promocao_cancela_em_vez_de_sair_da_partida(mesa):
    mesa.app.jogar(Partida(contra_computador=False, fen="8/P6k/8/8/8/8/7K/8 w - - 0 1"))
    tela = mesa.tela
    mesa.lance("a7", "a8")
    tecla(mesa, pygame.K_ESCAPE)
    assert mesa.tela is tela and tela.promovendo is None


def test_dica_nao_atrapalha_a_vez_do_computador(mesa):
    mesa.app.jogar(Partida(nivel=0, humano=chess.BLACK))
    mesa.tela.pedir_dica()
    assert not mesa.tela.pensando


def test_busca_descartada_para_de_gastar_o_processador():
    parar = threading.Event()
    threading.Timer(0.2, parar.set).start()
    comeco = time.monotonic()
    jogada = motor.escolher(chess.Board(), 20, 30.0, parar=parar)
    assert time.monotonic() - comeco < 3 and jogada in chess.Board().legal_moves
    assert temas.NIVEIS


def test_fechar_o_jogo_de_dentro_das_configuracoes_guarda_o_relogio(mesa):
    p = Partida(contra_computador=False, relogio=3)
    mesa.app.jogar(p)
    jogar(p, "e4")
    p.guardar()
    mesa.tela.atualizar(5_000)
    mesa.app.ir("configuracoes", voltar=mesa.tela)
    mesa.app.encerrar()
    assert Partida.salva().tempo[chess.BLACK] == 295_000


def test_restaurar_o_padrao_nao_apaga_os_desafios_resolvidos(mesa):
    a = mesa.app.ajustes
    a.resolvidos, a.tabuleiro = ["posicao"], 4
    mesa.app.ir("configuracoes")
    mesa.tela.padrao()
    assert a.resolvidos == ["posicao"] and a.tabuleiro == 0
