"""Peças de interface comuns a todas as telas."""

import pygame

from .. import arte, texto

ACENTO = (176, 54, 42)
ACENTO_CLARO = (197, 70, 55)


class Tela:
    """Cada quadro redesenha tudo e registra onde dá para clicar.

    As medidas são dadas numa janela de 1280 x 800 e convertidas por `px`.
    """

    def __init__(self, app):
        self.app = app
        self.ajustes = app.ajustes
        self.areas = []
        self.mouse = (-1, -1)

    def px(self, v):
        return int(v * self.u)

    def preparar(self, superficie, mouse):
        self.sup, self.mouse, self.areas = superficie, mouse, []
        largura, altura = superficie.get_size()
        self.u = min(largura / 1280, altura / 800)
        self.x0 = (largura - self.px(1280)) // 2
        self.y0 = (altura - self.px(800)) // 2
        fundo = self.app.fundo()
        self.cor = fundo
        if fundo.material == "liso":
            superficie.fill(fundo.cor)
        else:
            superficie.blit(self.app.papel(fundo, (largura, altura)), (0, 0))

    def ret(self, x, y, w, h):
        return pygame.Rect(self.x0 + self.px(x), self.y0 + self.px(y), self.px(w), self.px(h))

    def escrever(self, escrito, x, y, tamanho, cor=None, forte=False, titulo=False, ancora="topleft"):
        ponto = (self.x0 + self.px(x), self.y0 + self.px(y))
        return texto.escrever(
            self.sup, escrito, self.px(tamanho), cor or self.cor.texto, forte, titulo, **{ancora: ponto}
        )

    def paragrafo(self, escrito, x, y, largura, tamanho=19, cor=None, forte=False, entrelinha=1.5, medir=False):
        """Texto corrido que quebra a linha. Devolve o y depois da última linha; `medir` só calcula."""
        f = texto.fonte(self.px(tamanho), forte)
        maximo = self.px(largura)
        for trecho in escrito.split("\n"):
            linha = ""
            for palavra in trecho.split():
                tentativa = f"{linha} {palavra}".strip()
                if linha and f.size(tentativa)[0] > maximo:
                    if not medir:
                        self.escrever(linha, x, y, tamanho, cor, forte)
                    y += tamanho * entrelinha
                    linha = palavra
                else:
                    linha = tentativa
            if not medir:
                self.escrever(linha, x, y, tamanho, cor, forte)
            y += tamanho * entrelinha
        return y

    def linha(self, x, y, largura):
        r = self.ret(x, y, largura, 1)
        pygame.draw.line(self.sup, self.cor.linha, r.topleft, (r.right, r.y))

    def clicavel(self, area, acao):
        self.areas.append((area, acao))
        return area.collidepoint(self.mouse)

    def principal(self, escrito, x, y, w, acao, h=56):
        r = self.ret(x, y, w, h)
        sobre = self.clicavel(r, acao)
        pygame.draw.rect(self.sup, ACENTO_CLARO if sobre else ACENTO, r, border_radius=self.px(7))
        texto.escrever(self.sup, escrito, self.px(21), (255, 248, 240), True, center=r.center)

    def link(self, escrito, x, y, acao, tamanho=19, ativo=False, ancora="topleft", apagado=False):
        """Texto clicável. `ativo` marca a opção escolhida."""
        f = texto.fonte(self.px(tamanho), ativo)
        area = pygame.Rect((0, 0), f.size(escrito))
        setattr(area, ancora, (self.x0 + self.px(x), self.y0 + self.px(y)))
        sobre = not apagado and self.clicavel(area.inflate(self.px(10), self.px(8)), acao)
        cor = self.cor.texto if ativo or sobre else self.cor.fraco
        if apagado:
            cor = self.cor.linha
        self.sup.blit(f.render(escrito, True, cor), area)
        if ativo:
            pygame.draw.rect(self.sup, ACENTO_CLARO, (area.x, area.bottom + self.px(1), area.w, max(2, self.px(3))))
        return area

    def opcoes(self, nomes, escolhida, x, y, ao_escolher, largura=700, tamanho=19, vao=26):
        """Fila de opções em texto; quebra a linha quando não cabe. Devolve o y final."""
        cx = x
        for i, nome in enumerate(nomes):
            w = texto.fonte(self.px(tamanho), True).size(nome)[0] / self.u
            if cx + w > x + largura:
                cx, y = x, y + tamanho * 2
            self.link(nome, cx, y, lambda i=i: ao_escolher(i), tamanho, i == escolhida)
            cx += w + vao
        return y + tamanho * 1.7

    def peca_solta(self, estilo, simbolo, x, y, tamanho):
        self.sup.blit(arte.peca(estilo, simbolo, self.px(tamanho)), self.ret(x, y, tamanho, tamanho))

    # ---------- eventos ----------
    def clique(self, ponto):
        for area, acao in reversed(self.areas):
            if area.collidepoint(ponto):
                acao()
                return True
        return False

    def evento(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            self.clique(e.pos)

    def atualizar(self, ms):
        pass
