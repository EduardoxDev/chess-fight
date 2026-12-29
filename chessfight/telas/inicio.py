"""Menu principal, com uma partida clássica sendo jogada na mesa."""

import chess
import pygame

from .. import __version__, arte
from ..classicas import CLASSICAS
from ..online.cliente import endereco_do_servidor
from ..partida import Partida
from ..visao import VisaoPerspectiva
from .base import ACENTO_CLARO, Tela


class Inicio(Tela):
    def __init__(self, app):
        super().__init__(app)
        self.visao = VisaoPerspectiva(app.ajustes)
        self.classica = CLASSICAS[app.proxima_classica % len(CLASSICAS)]
        app.proxima_classica += 1
        self.lances = self.classica.lances.split()
        self.em_breve = not endereco_do_servidor()  # sem servidor, o online é só anunciado
        salva = Partida.salva()
        self.itens = []
        if salva:
            self.itens.append(("Continuar", lambda: app.jogar(salva)))
        self.itens += [
            ("Nova partida", lambda: app.ir("nova")),
            ("Jogar online", lambda: app.ir("online")),
            ("Aprender", lambda: app.ir("aprender")),
            ("Competir", lambda: app.ir("competir")),
            ("Desafios", lambda: app.ir("desafios")),
            ("Partidas", lambda: app.ir("partidas")),
            ("Novidades", lambda: app.ir("novidades")),
            ("Configurações", lambda: app.ir("configuracoes")),
            ("Sair", app.sair),
        ]
        self.cursor = 0
        self.ultimo_mouse = None
        self.reiniciar()

    def reiniciar(self):
        self.t, self.feitos, self.relogio = chess.Board(), 0, 0

    def atualizar(self, ms):
        self.relogio += ms
        if self.feitos < len(self.lances) and self.relogio > 1300:
            self.t.push_san(self.lances[self.feitos])
            self.feitos, self.relogio = self.feitos + 1, 0
        elif self.feitos == len(self.lances) and self.relogio > 5000:
            self.reiniciar()

    def desenhar(self):
        self.mesa()
        self.menu()

    def mesa(self):
        v = self.visao
        v.encaixar(self.ret(400, 20, 880, 700))
        v.fundo(self.sup)
        andando = self.t.peek() if self.feitos and self.relogio < 320 else None
        if self.t.is_check():
            v.xeque(self.sup, self.t.king(self.t.turn))
        v.pecas(self.sup, self.t, menos=(andando.to_square,) if andando else ())
        if andando:
            v.peca_andando(
                self.sup,
                self.t.piece_at(andando.to_square).symbol(),
                andando.from_square,
                andando.to_square,
                self.relogio / 320,
            )
        c = self.classica
        self.escrever(
            f"{c.nome}: {c.brancas} contra {c.pretas}, {c.local}", 840, 760, 16, self.cor.fraco, ancora="midtop"
        )

    def menu(self):
        x = 68
        self.escrever("Chess Fight", x, 96, 62, titulo=True)
        self.escrever(f"Versão {__version__}", x + 4, 178, 16, self.cor.fraco)
        passo = 44
        mexeu = self.mouse != self.ultimo_mouse
        self.ultimo_mouse = self.mouse
        for i, (nome, acao) in enumerate(self.itens):
            y = 232 + i * passo
            area = self.ret(x, y, 320, passo - 6)
            if self.clicavel(area, acao) and mexeu:
                self.cursor = i
            escolhido = i == self.cursor
            if escolhido:  # o cavalo marca onde você está
                tam = self.px(44)
                self.sup.blit(
                    arte.peca(self.ajustes.pecas, "N", tam), (self.x0 + self.px(x - 6), area.centery - tam // 2)
                )
            r = self.escrever(
                nome, x + 56, y + 23, 28, self.cor.texto if escolhido else self.cor.fraco, titulo=True, ancora="midleft"
            )
            if nome == "Jogar online" and self.em_breve:
                self.escrever("Em breve", (r.right - self.x0) / self.u + 14, y + 24, 15, ACENTO_CLARO, ancora="midleft")
            if nome == "Novidades" and self.ajustes.versao_vista != __version__:
                # há novidades que a pessoa ainda não abriu
                pygame.draw.circle(self.sup, ACENTO_CLARO, (r.right + self.px(14), r.centery), max(3, self.px(5)))

        vitorias, derrotas, empates = (sum(v[i] for v in self.ajustes.placar.values()) for i in range(3))
        if vitorias + derrotas + empates:
            self.escrever(
                f"{vitorias} vitórias   {derrotas} derrotas   {empates} empates", x + 4, 712, 17, self.cor.fraco
            )
        feitos = len(self.ajustes.resolvidos)
        if feitos:
            self.escrever(f"{feitos} de 24 desafios resolvidos", x + 4, 738, 17, self.cor.fraco)

    def evento(self, e):
        if e.type == pygame.KEYDOWN and e.key in (pygame.K_UP, pygame.K_DOWN):
            self.cursor = (self.cursor + (1 if e.key == pygame.K_DOWN else -1)) % len(self.itens)
        elif e.type == pygame.KEYDOWN and e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.itens[self.cursor][1]()
        else:
            super().evento(e)
