"""Escolhas antes de começar uma partida."""

import random

import chess
import pygame

from .. import temas, texto
from ..partida import Partida
from .base import ACENTO_CLARO, Tela


class Nova(Tela):
    def __init__(self, app):
        super().__init__(app)
        self.campo = None  # nome do ajuste que está recebendo digitação

    def mudar(self, nome, valor):
        setattr(self.ajustes, nome, valor)
        self.campo = None

    def secao(self, rotulo, y):
        self.escrever(rotulo, 190, y, 19, forte=True)
        self.linha(190, y - 18, 900)

    def entrada(self, atributo, rotulo, x, y):
        r = self.ret(x, y, 330, 40)
        ativo = self.campo == atributo
        self.clicavel(r, lambda: setattr(self, "campo", atributo))
        valor = getattr(self.ajustes, atributo)
        pygame.draw.line(
            self.sup,
            ACENTO_CLARO if ativo else self.cor.linha,
            r.bottomleft,
            r.bottomright,
            max(1, self.px(3 if ativo else 1)),
        )
        cursor = "|" if ativo and pygame.time.get_ticks() % 1000 < 500 else ""
        cor = self.cor.texto if valor or ativo else self.cor.fraco
        texto.escrever(
            self.sup,
            valor + cursor if valor or ativo else rotulo,
            self.px(20),
            cor,
            midleft=(r.x + self.px(2), r.centery),
        )

    def desenhar(self):
        a = self.ajustes
        self.link("Voltar", 190, 44, lambda: self.app.ir("inicio"))
        self.escrever("Nova partida", 190, 74, 46, titulo=True)

        self.secao("Adversário", 188)
        self.opcoes(
            ["Computador", "Outra pessoa"],
            0 if a.contra_computador else 1,
            420,
            188,
            lambda i: self.mudar("contra_computador", i == 0),
        )
        y = 250
        if a.contra_computador:
            self.secao("Dificuldade", y)
            self.opcoes([n[0] for n in temas.NIVEIS], a.nivel, 420, y, lambda i: self.mudar("nivel", i))
            self.secao("Você joga de", y + 68)
            self.opcoes(["Brancas", "Pretas", "Sorteio"], a.cor, 420, y + 68, lambda i: self.mudar("cor", i))
            y += 136
        self.secao("Variante", y)
        self.opcoes(["Clássico", "Xadrez960"], a.variante, 420, y, lambda i: self.mudar("variante", i))
        if a.variante:
            self.escrever("A primeira fileira é sorteada", 700, y + 2, 16, self.cor.fraco)
        y += 72
        self.secao("Relógio", y)
        self.opcoes([r[0] for r in temas.RELOGIOS], a.relogio, 420, y, lambda i: self.mudar("relogio", i))
        y += 74
        if a.contra_computador:
            self.secao("Seu nome", y)
            self.entrada("nome_brancas", "Você", 420, y - 8)
        else:
            self.secao("Nomes", y)
            self.entrada("nome_brancas", "Quem joga de brancas", 420, y - 8)
            self.entrada("nome_pretas", "Quem joga de pretas", 780, y - 8)
        self.principal("Começar", 420, 704, 330, self.comecar)

    def comecar(self):
        a = self.ajustes
        a.salvar()
        humano = [chess.WHITE, chess.BLACK, random.choice(chess.COLORS)][a.cor]
        nomes = (a.nome_brancas, a.nome_pretas)
        if a.contra_computador and not humano:
            nomes = ("", a.nome_brancas)
        fen = None
        if a.variante:
            fen = chess.Board.from_chess960_pos(random.randrange(960)).fen()
        self.app.jogar(Partida(a.contra_computador, a.nivel, humano, a.relogio, nomes, fen, bool(a.variante)))

    def evento(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if not self.clique(e.pos):
                self.campo = None
        elif e.type == pygame.TEXTINPUT and self.campo:
            setattr(self.ajustes, self.campo, (getattr(self.ajustes, self.campo) + e.text)[:18])
        elif e.type == pygame.KEYDOWN:
            if e.key == pygame.K_BACKSPACE and self.campo:
                setattr(self.ajustes, self.campo, getattr(self.ajustes, self.campo)[:-1])
            elif e.key == pygame.K_ESCAPE:
                self.app.ir("inicio")
            elif e.key == pygame.K_RETURN:
                self.comecar()
