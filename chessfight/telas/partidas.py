"""Assistir às partidas clássicas e rever as suas."""

import chess
import pygame

from .. import ajustes, temas, visao
from ..classicas import CLASSICAS
from ..partida import HISTORICO, LETRAS, destino_do_ultimo
from .base import ACENTO_CLARO, Tela

POR_PAGINA = 7


def montar(inicio, jogadas, notacao):
    """Lista de (jogada, anotação em português). `notacao` é "san" ou "uci"."""
    t, saida = inicio.copy(), []
    for j in jogadas:
        jogada = t.parse_san(j) if notacao == "san" else t.parse_uci(j)
        san = t.san(jogada)
        if not san.startswith("O"):
            san = "".join(LETRAS.get(c, c) for c in san)
        saida.append((jogada, san))
        t.push(jogada)
    return saida


class Partidas(Tela):
    def __init__(self, app):
        super().__init__(app)
        self.historico = ajustes.ler(HISTORICO, [])
        self.visao = visao.criar(app.ajustes)
        self.aba = 0  # 0 clássicas, 1 suas
        self.pagina = 0
        self.abrir(0)

    def fichas(self):
        """(título, subtítulo, posição inicial, jogadas, notação) de cada partida da aba."""
        if self.aba == 0:
            return [
                (c.nome, f"{c.brancas} contra {c.pretas}, {c.local}", chess.Board(), c.lances.split(), "san")
                for c in CLASSICAS
            ]
        return [
            (
                f"{h['brancas']} contra {h['pretas']}",
                f"{h['data']}   {h['detalhe']}",
                chess.Board(h["fen"], chess960=h["chess960"]),
                h["jogadas"],
                "uci",
            )
            for h in self.historico
        ]

    def abrir(self, indice):
        fichas = self.fichas()
        self.indice = indice
        self.inicio, self.jogadas = chess.Board(), []
        if fichas:
            _, _, self.inicio, brutas, notacao = fichas[indice]
            self.jogadas = montar(self.inicio, brutas, notacao)
        self.ver(0)
        self.tocando = False

    def trocar_aba(self, aba):
        self.aba, self.pagina = aba, 0
        self.abrir(0)

    def ver(self, lance, animar=False):
        lance = max(0, min(len(self.jogadas), lance))
        self.t = self.inicio.copy()
        for jogada, _ in self.jogadas[:lance]:
            self.t.push(jogada)
        self.lance, self.espera = lance, 0
        self.animado = pygame.time.get_ticks() if animar else 0

    def avancar(self):
        if self.lance < len(self.jogadas):
            self.ver(self.lance + 1, animar=True)
            self.app.som.tocar(self.t.is_check())
        else:
            self.tocando = False

    def tocar(self):
        if self.lance == len(self.jogadas):
            self.ver(0)
        self.tocando = not self.tocando

    def atualizar(self, ms):
        if self.tocando:
            self.espera += ms
            if self.espera > 1100:
                self.avancar()

    def desenhar(self):
        v = self.visao
        v.encaixar(self.ret(24, 20, 690, 690))
        v.fundo(self.sup)
        ultima = self.t.peek() if self.t.move_stack else None
        if ultima and self.ajustes.destacar_ultimo:
            v.pintar(self.sup, ultima.from_square, (232, 180, 62), 95)
            v.pintar(self.sup, ultima.to_square, (232, 180, 62), 95)
        if self.t.is_check():
            v.xeque(self.sup, self.t.king(self.t.turn))
        avanco = (pygame.time.get_ticks() - self.animado) / 260
        andando = ultima if ultima and avanco < 1 else None
        para = destino_do_ultimo(self.t) if andando else None
        v.pecas(self.sup, self.t, menos=(para,) if andando else ())
        if andando:
            v.peca_andando(self.sup, self.t.piece_at(para).symbol(), andando.from_square, para, avanco)

        for rotulo, x, acao in (
            ("Início", 60, lambda: self.ver(0)),
            ("Anterior", 190, lambda: self.ver(self.lance - 1)),
            ("Pausar" if self.tocando else "Assistir", 330, self.tocar),
            ("Próximo", 470, self.avancar),
            ("Fim", 610, lambda: self.ver(len(self.jogadas))),
        ):
            self.link(rotulo, x, 728, acao, 21, apagado=not self.jogadas)
        if self.lance:
            jogada = self.jogadas[self.lance - 1][1]
            numero = (self.lance + 1) // 2
            self.escrever(
                f"{numero}{'.' if self.lance % 2 else '...'} {jogada}", 369, 764, 17, self.cor.fraco, ancora="midtop"
            )
        self.lista()

    def lista(self):
        x = 760
        self.link("Voltar", x, 30, lambda: self.app.ir("inicio"))
        self.escrever("Partidas", x, 64, 42, titulo=True)
        self.link("Clássicas", x, 140, lambda: self.trocar_aba(0), 20, self.aba == 0)
        self.link("Suas partidas", x + 130, 140, lambda: self.trocar_aba(1), 20, self.aba == 1)
        self.linha(x, 184, 470)
        fichas = self.fichas()
        if not fichas:
            self.escrever("Termine uma partida e ela aparece aqui", x, 204, 19, self.cor.fraco)
        comeco = self.pagina * POR_PAGINA
        for i, (titulo, sub, *_) in enumerate(fichas[comeco : comeco + POR_PAGINA], comeco):
            y = 200 + (i - comeco) * 60
            sobre = self.clicavel(self.ret(x, y, 470, 54), lambda i=i: self.abrir(i))
            escolhida = i == self.indice
            if escolhida:
                pygame.draw.rect(self.sup, ACENTO_CLARO, self.ret(x - 16, y + 4, 4, 44))
            self.escrever(titulo, x, y + 2, 19, self.cor.texto if escolhida or sobre else self.cor.fraco, escolhida)
            self.escrever(sub, x, y + 30, 14, self.cor.fraco)
        paginas = (len(fichas) - 1) // POR_PAGINA + 1
        if paginas > 1:
            self.link(
                "Mais recentes", x, 632, lambda: setattr(self, "pagina", self.pagina - 1), 17, apagado=not self.pagina
            )
            self.link(
                "Mais antigas",
                x + 160,
                632,
                lambda: setattr(self, "pagina", self.pagina + 1),
                17,
                apagado=self.pagina >= paginas - 1,
            )
        if self.aba == 1 and self.ajustes.placar:
            self.linha(x, 668, 470)
            for rotulo, cx in (("Vitórias", 1040), ("Derrotas", 1138), ("Empates", 1230)):
                self.escrever(rotulo, cx, 676, 13, self.cor.fraco, ancora="topright")
            for i, (nivel, numeros) in enumerate(sorted(self.ajustes.placar.items())):
                y = 698 + i * 20
                self.escrever(temas.NIVEIS[int(nivel)][0], x, y, 15, self.cor.fraco)
                for n, cx in zip(numeros, (1040, 1138, 1230), strict=True):
                    self.escrever(str(n), cx, y, 15, ancora="topright")

    def evento(self, e):
        if e.type == pygame.KEYDOWN:
            teclas = {
                pygame.K_LEFT: lambda: self.ver(self.lance - 1),
                pygame.K_RIGHT: self.avancar,
                pygame.K_SPACE: self.tocar,
                pygame.K_HOME: lambda: self.ver(0),
                pygame.K_END: lambda: self.ver(len(self.jogadas)),
                pygame.K_ESCAPE: lambda: self.app.ir("inicio"),
            }
            if e.key in teclas:
                teclas[e.key]()
        else:
            super().evento(e)
