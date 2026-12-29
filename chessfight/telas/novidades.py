"""O que mudou em cada versão, com rolagem."""

import pygame

from .. import __version__, novidades
from ..arte import RECURSOS
from .base import ACENTO_CLARO, Tela

X, LARGURA = 340, 880
TOPO, BASE = 40, 776  # área que rola
FOTO = (428, 268)


class Novidades(Tela):
    def __init__(self, app):
        super().__init__(app)
        self.versoes = novidades.versoes()
        self.escolhida = 0
        self.rolagem = 0
        self.alto = 0  # altura do conteúdo, medida ao desenhar
        self.fotos = {}
        if self.ajustes.versao_vista != __version__:
            self.ajustes.versao_vista = __version__
            self.ajustes.salvar()

    def escolher(self, i):
        self.escolhida, self.rolagem = i, 0

    def rolar(self, quanto):
        self.rolagem = max(0, min(self.rolagem + quanto, self.alto - (BASE - TOPO)))

    def foto(self, nome, tamanho):
        if (nome, tamanho) not in self.fotos:
            imagem = pygame.image.load(str(RECURSOS / "novidades" / nome))
            self.fotos[nome, tamanho] = pygame.transform.smoothscale(imagem, tamanho)
        return self.fotos[nome, tamanho]

    def desenhar(self):
        self.link("Voltar", 60, 34, lambda: self.app.ir("inicio"))
        self.escrever("Novidades", 60, 66, 42, titulo=True)
        for i, v in enumerate(self.versoes):
            y = 156 + i * 70
            sobre = self.clicavel(self.ret(60, y, 240, 62), lambda i=i: self.escolher(i))
            escolhida = i == self.escolhida
            if escolhida:
                pygame.draw.rect(self.sup, ACENTO_CLARO, self.ret(44, y + 6, 4, 50))
            cor = self.cor.texto if escolhida or sobre else self.cor.fraco
            self.escrever(v["versao"], 60, y + 2, 24, cor, titulo=True)
            self.escrever(novidades.data(v), 60, y + 36, 15, self.cor.fraco)

        self.conteudo(self.versoes[self.escolhida])

    def conteudo(self, v):
        area = self.ret(X - 8, TOPO, LARGURA + 24, BASE - TOPO)
        fixas = len(self.areas)
        self.sup.set_clip(area)
        y = TOPO - self.rolagem
        nome = f"Versão {v['versao']}" if v["versao"][0].isdigit() else v["versao"]
        self.escrever(nome, X, y, 34, titulo=True)
        self.escrever(novidades.data(v), X + LARGURA, y + 14, 17, self.cor.fraco, ancora="topright")
        y = self.paragrafo(v["resumo"], X, y + 50, LARGURA, 19) + 20

        fim = y  # base da fileira de fotos atual
        for i, destaque in enumerate(v.get("destaques", [])):
            x = X + (i % 2) * (LARGURA - FOTO[0])
            if i % 2 == 0:
                if i:
                    y = fim + 24
                fim = y
            r = self.ret(x, y, *FOTO)
            tela, opcoes = destaque.get("abrir"), destaque.get("opcoes", {})
            sobre = bool(tela) and self.clicavel(
                self.ret(x, y, FOTO[0], FOTO[1] + 40), lambda t=tela, o=opcoes: self.app.ir(t, **o)
            )
            if r.colliderect(area):
                self.sup.blit(self.foto(destaque["imagem"], r.size), r)
                pygame.draw.rect(
                    self.sup, ACENTO_CLARO if sobre else self.cor.linha, r, max(1, self.px(2 if sobre else 1))
                )
            abaixo = y + FOTO[1] + 10
            self.escrever(destaque["titulo"], x, abaixo, 19, forte=True)
            if tela:
                self.escrever("Abrir", x + FOTO[0], abaixo, 19, ACENTO_CLARO, True, ancora="topright")
            fim = max(fim, self.paragrafo(destaque["texto"], x, abaixo + 30, FOTO[0], 16, self.cor.fraco))
        if v.get("destaques"):
            y = fim + 28

        for chave, nome in novidades.SECOES:
            itens = v.get(chave)
            if not itens:
                continue
            self.escrever(nome, X, y, 26, titulo=True)
            y += 46
            for item in itens:
                self.linha(X, y - 8, LARGURA)
                y = self.paragrafo(item, X, y, LARGURA, 18) + 16
            y += 18

        self.sup.set_clip(None)
        self.alto = y + self.rolagem - TOPO
        # o que rolou para fora da área não recebe clique
        self.areas[fixas:] = [(r.clip(area), acao) for r, acao in self.areas[fixas:] if r.colliderect(area)]
        if self.alto > BASE - TOPO:  # posição na página
            trilho = BASE - TOPO
            parte = trilho * trilho / self.alto
            pos = TOPO + (trilho - parte) * self.rolagem / (self.alto - trilho)
            pygame.draw.rect(self.sup, self.cor.linha, self.ret(1244, pos, 5, parte), border_radius=self.px(3))

    def evento(self, e):
        if e.type == pygame.MOUSEWHEEL:
            self.rolar(-e.y * 70)
        elif e.type == pygame.KEYDOWN:
            passos = {
                pygame.K_DOWN: 70,
                pygame.K_UP: -70,
                pygame.K_PAGEDOWN: 600,
                pygame.K_PAGEUP: -600,
                pygame.K_END: 100_000,
                pygame.K_HOME: -100_000,
            }
            if e.key == pygame.K_ESCAPE:
                self.app.ir("inicio")
            elif e.key in passos:
                self.rolar(passos[e.key])
        else:
            super().evento(e)
