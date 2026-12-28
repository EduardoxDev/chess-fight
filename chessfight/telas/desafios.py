"""Desafios de mate: a lista e a resolução."""

import json

import chess
import pygame

from .. import visao
from ..arte import RECURSOS
from ..problemas import jogada_resolve, melhor_defesa, solucoes
from ..visao import Visao
from .base import ACENTO_CLARO, Tela
from .interacao import ComTabuleiro


def carregar():
    return json.loads((RECURSOS / "desafios.json").read_text(encoding="utf-8"))


class Desafios(Tela):
    """Todos os desafios de uma vez, cada um com a sua posição."""

    def __init__(self, app):
        super().__init__(app)
        self.desafios = carregar()
        self.miniaturas = {}

    def miniatura(self, indice, lado):
        chave = indice, lado
        if chave not in self.miniaturas:
            v = Visao(self.ajustes)
            moldura = pygame.Rect(0, 0, lado * 2, lado * 2)
            v.encaixar(moldura)
            img = pygame.Surface(moldura.size, pygame.SRCALPHA)
            v.fundo(img)
            v.pecas(img, chess.Board(self.desafios[indice]["fen"]))
            self.miniaturas[chave] = pygame.transform.smoothscale(img, (lado, lado))
        return self.miniaturas[chave]

    def desenhar(self):
        self.link("Voltar", 60, 34, lambda: self.app.ir("inicio"))
        self.escrever("Desafios", 60, 66, 42, titulo=True)
        self.escrever(
            f"{len(self.ajustes.resolvidos)} de {len(self.desafios)} resolvidos",
            1220,
            90,
            18,
            self.cor.fraco,
            ancora="topright",
        )
        for i, desafio in enumerate(self.desafios):
            grupo, posicao = divmod(i, 12)  # um grupo por tipo de mate, lado a lado
            x, y = 60 + grupo * 600 + (posicao % 4) * 142, 200 + (posicao // 4) * 188
            r = self.ret(x, y, 128, 128)
            sobre = self.clicavel(self.ret(x, y, 128, 164), lambda i=i: self.app.ir("desafio", indice=i))
            self.sup.blit(self.miniatura(i, r.w), r)
            feito = desafio["fen"] in self.ajustes.resolvidos
            if sobre:
                pygame.draw.rect(self.sup, ACENTO_CLARO, r.inflate(self.px(8), self.px(8)), max(2, self.px(3)))
            self.escrever(str(i + 1), x, y + 138, 16, ACENTO_CLARO if feito else self.cor.texto, sobre)
        for grupo, lances in enumerate((1, 2)):
            self.escrever(f"Mate em {lances}", 60 + grupo * 600, 156, 22, titulo=True)

    def evento(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.app.ir("inicio")
        else:
            super().evento(e)


class Desafio(ComTabuleiro):
    def __init__(self, app, indice=0):
        super().__init__(app)
        self.desafios = carregar()
        self.indice = indice % len(self.desafios)
        self.visao = visao.criar(app.ajustes)
        self.reiniciar()

    def reiniciar(self):
        dados = self.desafios[self.indice]
        self.t = chess.Board(dados["fen"])
        self.restam = dados["lances"]
        self.escolhida, self.arrastando, self.animacao = None, False, None
        self.resposta_em = None
        self.dica = None
        self.mensagem = "Encontre o mate"

    def tabuleiro(self):
        return self.t

    def pode_mexer(self):
        return self.t.turn == chess.WHITE and not self.t.is_game_over()

    def mover(self, jogada, animar=True):
        captura = self.t.is_capture(jogada)
        if animar:
            self.animar(self.t, jogada)
        self.t.push(jogada)
        self.escolhida, self.arrastando, self.dica = None, False, None
        self.app.som.tocar(captura or self.t.is_check())

    def tentar(self, origem, destino, animar):
        jogadas = [j for j in self.t.legal_moves if j.from_square == origem and j.to_square == destino]
        if not jogadas:
            return False
        certa = next((j for j in jogadas if jogada_resolve(self.t, j, self.restam)), None)
        if certa is None:
            self.escolhida, self.arrastando = None, False
            self.mensagem = "Essa não força o mate, tente outra"
            return True
        self.mover(certa, animar)
        if self.t.is_checkmate():
            self.mensagem = "Xeque-mate, desafio resolvido"
            self.app.som.fim()
            fen = self.desafios[self.indice]["fen"]
            if fen not in self.ajustes.resolvidos:
                self.ajustes.resolvidos.append(fen)
                self.ajustes.salvar()
        else:
            self.restam -= 1
            self.mensagem = "Agora termine"
            self.resposta_em = pygame.time.get_ticks() + 600
        return True

    def atualizar(self, ms):
        if self.resposta_em and pygame.time.get_ticks() >= self.resposta_em:
            self.resposta_em = None
            self.mover(melhor_defesa(self.t, self.restam))

    def mostrar_dica(self):
        if self.pode_mexer():
            self.dica = solucoes(self.t, self.restam)[0].from_square

    def desenhar(self):
        v = self.visao
        v.encaixar(self.ret(24, 40, 728, 720))
        dados = self.desafios[self.indice]
        self.link("Voltar aos desafios", 800, 34, lambda: self.app.ir("desafios"))
        self.escrever(f"Desafio {self.indice + 1}", 800, 90, 46, titulo=True)
        self.escrever(f"Brancas jogam e dão mate em {dados['lances']}", 800, 160, 22)
        self.linha(800, 210, 420)
        self.escrever(self.mensagem, 800, 232, 20, ACENTO_CLARO if self.t.is_checkmate() else self.cor.fraco)
        if self.t.is_checkmate():
            self.principal("Próximo desafio", 800, 560, 420, lambda: self.app.ir("desafio", indice=self.indice + 1))
        else:
            self.link("Dica", 800, 580, self.mostrar_dica, 22, apagado=not self.pode_mexer())
        self.link("Recomeçar", 800, 650, self.reiniciar, 22)
        v.fundo(self.sup)
        if self.dica is not None:
            v.pintar(self.sup, self.dica, (40, 108, 200), 150)
        self.pecas_em_jogo(self.t)

    def evento(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            casa = self.visao.casa_em(e.pos)
            if not self.clique(e.pos) and casa is not None:
                self.apertou_casa(casa)
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            self.soltou(e.pos)
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.app.ir("desafios")
