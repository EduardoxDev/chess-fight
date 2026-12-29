"""Escolher e arrastar peças; usado pela partida e pelos desafios."""

import chess
import pygame

from .. import arte
from ..partida import destino_do_ultimo
from ..visao import OURO
from .base import Tela

DURACAO = [0, 140, 230, 420]  # ms, por velocidade de animação
PROMOCOES = [chess.QUEEN, chess.ROOK, chess.BISHOP, chess.KNIGHT]


class ComTabuleiro(Tela):
    """A tela filha define `tabuleiro()`, `pode_mexer()` e `tentar()`."""

    def __init__(self, app):
        super().__init__(app)
        self.escolhida = None
        self.arrastando = False
        self.animacao = None

    def animar(self, t, jogada):
        """Chamar antes de fazer a jogada em `t`."""
        casa = jogada.to_square
        if t.is_en_passant(jogada):
            casa = chess.square(chess.square_file(casa), chess.square_rank(jogada.from_square))
        morta = t.piece_at(casa) if t.is_capture(jogada) else None
        if self.ajustes.animacao:
            self.animacao = jogada, pygame.time.get_ticks(), morta, casa

    def pecas_em_jogo(self, t):
        v = self.visao
        if t.move_stack and self.ajustes.destacar_ultimo:
            ultima = t.peek()
            v.pintar(self.sup, ultima.from_square, OURO, 95)
            v.pintar(self.sup, ultima.to_square, OURO, 95)
        if t.is_check():
            v.xeque(self.sup, t.king(t.turn))
        sobre = v.casa_em(self.mouse)
        erguidas = {}
        if self.escolhida is not None:
            v.pintar(self.sup, self.escolhida, OURO, 150)
            if self.ajustes.mostrar_jogadas:
                v.marcar_destinos(self.sup, t, self.escolhida, sobre)
            erguidas[self.escolhida] = 0.45
        elif sobre is not None and self.pode_mexer() and t.color_at(sobre) == t.turn:
            erguidas[sobre] = 0.2

        escondidas = {self.escolhida} if self.arrastando else set()
        anim = None
        if self.animacao:
            jogada, inicio, morta, onde = self.animacao
            avanco = (pygame.time.get_ticks() - inicio) / DURACAO[self.ajustes.animacao or 2]
            para = destino_do_ultimo(t) if t.move_stack else None
            if avanco >= 1 or para is None:
                self.animacao = None
            else:
                anim = jogada, para, avanco, morta, onde
                escondidas.add(para)
        v.pecas(self.sup, t, escondidas, erguidas)

        if anim:
            jogada, para, avanco, morta, onde = anim
            if morta:  # a capturada some aos poucos
                v.peca_na_casa(self.sup, morta.symbol(), onde, alfa=int(255 * (1 - avanco)))
            v.peca_andando(self.sup, t.piece_at(para).symbol(), jogada.from_square, para, avanco)
        if self.arrastando and self.escolhida is not None:
            v.peca_no_ponto(self.sup, t.piece_at(self.escolhida).symbol(), self.mouse)

    def escolher_promocao(self, cor, ao_escolher):
        """Véu sobre o tabuleiro com as quatro peças; só elas respondem ao clique."""
        v, s = self.visao, self.visao.s
        self.areas = []
        veu = pygame.Surface(v.area.size, pygame.SRCALPHA)
        veu.fill((15, 10, 6, 165))
        self.sup.blit(veu, v.area)
        self.opcoes_promocao = []
        for i, tipo in enumerate(PROMOCOES):
            r = pygame.Rect(v.area.centerx - 2 * s + i * s, v.area.centery - s // 2, s, s)
            pygame.draw.rect(self.sup, (226, 197, 150), r.inflate(-4, -4), border_radius=s // 10)
            self.sup.blit(arte.peca(self.ajustes.pecas, chess.Piece(tipo, cor).symbol(), s), r)
            self.opcoes_promocao.append((r, tipo))
            self.clicavel(r, lambda tipo=tipo: ao_escolher(tipo))

    def apertou_casa(self, casa):
        if not self.pode_mexer():
            return
        t = self.tabuleiro()
        if self.escolhida is not None and self.tentar(self.escolhida, casa, True):
            return
        if t.color_at(casa) == t.turn:
            self.escolhida, self.arrastando = casa, True
        else:
            self.escolhida = None

    def soltou(self, ponto):
        if not self.arrastando:
            return
        self.arrastando = False
        casa = self.visao.casa_em(ponto)
        if casa is not None and casa != self.escolhida:
            self.tentar(self.escolhida, casa, False)
