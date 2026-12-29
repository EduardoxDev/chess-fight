"""Desenha o tabuleiro, plano ou em perspectiva, com o visual escolhido.

As telas só conhecem casas e pontos; a geometria fica toda aqui.
"""

import math
import random

import chess
import pygame

from . import arte, temas, texto
from .partida import destino

OURO = (232, 180, 62)
VERDE = (46, 140, 70)


class Visao:
    """Tabuleiro visto de cima."""

    em_perspectiva = False

    def __init__(self, ajustes):
        self.ajustes = ajustes
        self.s = 1
        self.area = pygame.Rect(0, 0, 8, 8)
        self.invertido = False
        self._base = None, None

    # ---------- geometria ----------
    def encaixar(self, area):
        """Coloca o tabuleiro, com moldura, no centro do retângulo dado."""
        largura = temas.MOLDURAS[self.ajustes.moldura % len(temas.MOLDURAS)].largura
        externo = min(area.w, area.h)
        self.s = max(4, int(externo / (8 + 2 * largura)))
        self.borda = int(self.s * largura)
        lado = 8 * self.s + 2 * self.borda
        self.moldura = pygame.Rect(0, 0, lado, lado)
        self.moldura.center = area.center
        self.area = self.moldura.inflate(-2 * self.borda, -2 * self.borda)

    def _coluna_linha(self, casa):
        """Posição na tela: coluna da esquerda para a direita, linha de cima para baixo."""
        col, lin = chess.square_file(casa), 7 - chess.square_rank(casa)
        return (7 - col, 7 - lin) if self.invertido else (col, lin)

    def _casa(self, col, lin):
        if self.invertido:
            col, lin = 7 - col, 7 - lin
        return chess.square(col, 7 - lin)

    def retangulo(self, casa):
        col, lin = self._coluna_linha(casa)
        return pygame.Rect(self.area.x + col * self.s, self.area.y + lin * self.s, self.s, self.s)

    def centro(self, casa):
        return self.retangulo(casa).center

    def tamanho(self, casa):
        return self.s

    def casa_em(self, ponto):
        if not self.area.collidepoint(ponto):
            return None
        return self._casa((ponto[0] - self.area.x) // self.s, (ponto[1] - self.area.y) // self.s)

    # ---------- fundo do tabuleiro ----------
    def montar_quadro(self, s, borda, coordenadas):
        """Moldura e casas, sem sombra."""
        a = self.ajustes
        tab = temas.TABULEIROS[a.tabuleiro % len(temas.TABULEIROS)]
        mol = temas.MOLDURAS[a.moldura % len(temas.MOLDURAS)]
        lado, raio = 8 * s + 2 * borda, s // 9
        quadro = pygame.Surface((lado, lado), pygame.SRCALPHA)
        if mol.material != "nenhuma":
            pygame.draw.rect(quadro, (255, 255, 255), quadro.get_rect(), border_radius=raio)
            tex = pygame.transform.smoothscale(arte.textura(mol.material, mol.cor, 23), (lado, lado))
            quadro.blit(tex, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
            pygame.draw.rect(quadro, mol.filete, quadro.get_rect(), max(1, s // 45), border_radius=raio)
            if mol.material == "couro":  # costura
                passo, c = max(6, s // 6), borda // 5
                for i in range(c, lado - c, passo):
                    fim = min(i + passo // 2, lado - c)
                    for y in (c, lado - c):
                        pygame.draw.line(quadro, mol.filete, (i, y), (fim, y), 1)
                        pygame.draw.line(quadro, mol.filete, (y, i), (y, fim), 1)
            pygame.draw.rect(quadro, mol.filete, (borda - 3, borda - 3, 8 * s + 6, 8 * s + 6), max(1, s // 45))

        sorte = random.Random(5)
        grandes = [
            pygame.transform.smoothscale(arte.textura(tab.material, cor, semente), (s * 4, s * 8))
            for cor, semente in ((tab.escura, 11), (tab.clara, 4))
        ]
        for lin in range(8):
            for col in range(8):
                corte = pygame.Rect(sorte.randrange(s * 3 + 1), sorte.randrange(s * 7 + 1), s, s)
                quadro.blit(grandes[(col + lin + 1) % 2], (borda + col * s, borda + lin * s), corte)
        if coordenadas:
            self._coordenadas(quadro, s, borda, tab, mol)
        return quadro

    def _coordenadas(self, img, s, b, tab, mol):
        lado = 8 * s + 2 * b
        colunas = "abcdefgh"[::-1] if self.invertido else "abcdefgh"
        linhas = "12345678" if self.invertido else "87654321"
        na_moldura = b >= s * 0.25
        f = max(8, int(b * 0.55) if na_moldura else s // 6)
        for i in range(8):
            meio = b + i * s + s // 2
            if na_moldura:
                # em perspectiva, as letras do fundo ficariam atrás das peças
                for y in (lado - b // 2,) if self.em_perspectiva else (b // 2, lado - b // 2):
                    texto.escrever(img, colunas[i], f, mol.letras, forte=True, center=(meio, y))
                for x in (b // 2, lado - b // 2):
                    texto.escrever(img, linhas[i], f, mol.letras, forte=True, center=(x, meio))
            else:  # moldura fina: coordenadas dentro das casas
                texto.escrever(
                    img,
                    colunas[i],
                    f,
                    tab.clara if i % 2 == 0 else tab.escura,
                    forte=True,
                    bottomright=(b + (i + 1) * s - s // 20, b + 8 * s),
                )
                texto.escrever(
                    img,
                    linhas[i],
                    f,
                    tab.escura if i % 2 == 0 else tab.clara,
                    forte=True,
                    topleft=(b + s // 20, b + i * s),
                )

    def _chave(self):
        a = self.ajustes
        return self.s, self.borda, a.tabuleiro, a.moldura, a.coordenadas, self.invertido, tuple(self.moldura)

    def _montar(self):
        s, lado = self.s, self.moldura.w
        folga = max(2, s // 2)
        img = pygame.Surface((lado + 2 * folga, lado + 2 * folga), pygame.SRCALPHA)
        pygame.draw.rect(img, (0, 0, 0, 130), (folga, folga + s // 8, lado, lado), border_radius=s // 9)
        img = pygame.transform.gaussian_blur(img, max(1, s // 7))
        img.blit(self.montar_quadro(s, self.borda, self.ajustes.coordenadas), (folga, folga))
        return img, (self.moldura.x - folga, self.moldura.y - folga)

    def fundo(self, tela):
        if self._base[0] != self._chave():
            self._base = self._chave(), self._montar()
        img, (dx, dy) = self._base[1]
        tela.blit(img, (dx, dy))

    # ---------- marcas sobre as casas ----------
    def pintar(self, tela, casa, cor, alfa):
        veu = pygame.Surface((self.s, self.s), pygame.SRCALPHA)
        veu.fill((*cor, alfa))
        tela.blit(veu, self.retangulo(casa))

    def _disco(self, tela, casa, cor, raio, espessura=0):
        """Círculo deitado sobre a casa; `raio` e `espessura` em frações dela."""
        s = self.tamanho(casa)
        achatar = 0.72 if self.em_perspectiva else 1
        grande = pygame.Surface((4 * s, 4 * s), pygame.SRCALPHA)  # em dobro, para alisar a borda
        pygame.draw.circle(grande, cor, (2 * s, 2 * s), int(2 * s * raio), int(2 * s * espessura))
        img = pygame.transform.smoothscale(grande, (2 * s, int(2 * s * achatar)))
        tela.blit(img, img.get_rect(center=self.centro(casa)))

    def xeque(self, tela, casa):
        for i in range(9, 0, -1):
            self._disco(tela, casa, (205, 30, 20, 30), 0.08 + i * 0.055)

    def marcar_destinos(self, tela, t, origem, sobre):
        for j in t.legal_moves:
            if j.from_square != origem:
                continue
            if t.chess960 and t.is_castling(j):  # marca também onde o rei vai parar
                self._disco(tela, destino(t, j), (30, 16, 6, 110), 0.16)
            if j.to_square == sobre:
                self.pintar(tela, sobre, OURO, 120)
            if t.is_capture(j):
                self._disco(tela, j.to_square, (30, 16, 6, 125), 0.48, 0.07)
            else:
                self._disco(tela, j.to_square, (30, 16, 6, 110), 0.16)

    def seta(self, tela, de, para, cor=VERDE):
        if de == para:
            self._disco(tela, de, (*cor, 200), 0.47, 0.08)
            return
        s = (self.tamanho(de) + self.tamanho(para)) / 2
        folha = pygame.Surface(tela.get_size(), pygame.SRCALPHA)
        a, b = pygame.Vector2(self.centro(de)), pygame.Vector2(self.centro(para))
        rumo = (b - a).normalize()
        lado = pygame.Vector2(-rumo.y, rumo.x)
        base, ponta, largo = a + rumo * s * 0.25, b - rumo * s * 0.42, s * 0.09
        pygame.draw.polygon(
            folha,
            (*cor, 190),
            [
                base + lado * largo,
                ponta + lado * largo,
                ponta + lado * s * 0.26,
                b,
                ponta - lado * s * 0.26,
                ponta - lado * largo,
                base - lado * largo,
            ],
        )
        tela.blit(folha, (0, 0))

    # ---------- peças ----------
    def _sprite(self, tela, simbolo, ponto, s, altura, alfa):
        """Peça centrada em `ponto`; `altura` vai de 0 (apoiada) a 1 (na mão)."""
        estilo = self.ajustes.pecas
        tam = max(4, int(s * (0.96 + 0.1 * altura)))
        x, y = ponto[0] - tam / 2, ponto[1] - tam / 2
        if alfa < 255:
            img = arte.peca(estilo, simbolo, tam).copy()
            img.set_alpha(alfa)
            tela.blit(img, (x, y))
            return
        raio = max(1, s // 24 + int(altura * s / 18))
        desce = s * (0.04 + 0.14 * altura)
        tela.blit(arte.sombra(estilo, simbolo, tam, raio), (x - 2 * raio + desce * 0.5, y - 2 * raio + desce))
        tela.blit(arte.peca(estilo, simbolo, tam), (x, y - s * 0.09 * altura))

    def peca_na_casa(self, tela, simbolo, casa, altura=0.0, alfa=255):
        self._sprite(tela, simbolo, self.centro(casa), self.tamanho(casa), altura, alfa)

    def peca_no_ponto(self, tela, simbolo, ponto, altura=1.0):
        casa = self.casa_em(ponto)
        self._sprite(tela, simbolo, ponto, self.s if casa is None else self.tamanho(casa), altura, 255)

    def peca_andando(self, tela, simbolo, de, para, avanco):
        andou = avanco * avanco * (3 - 2 * avanco)
        a, b = pygame.Vector2(self.centro(de)), pygame.Vector2(self.centro(para))
        s = int(self.tamanho(de) + (self.tamanho(para) - self.tamanho(de)) * andou)
        self._sprite(tela, simbolo, a.lerp(b, andou), s, math.sin(math.pi * avanco) * 0.7, 255)

    def pecas(self, tela, t, menos=(), erguidas=None):
        erguidas = erguidas or {}
        for casa, p in sorted(t.piece_map().items(), key=lambda item: self.centro(item[0])[1]):
            if casa not in menos:
                self.peca_na_casa(tela, p.symbol(), casa, erguidas.get(casa, 0))


class VisaoPerspectiva(Visao):
    """Tabuleiro visto por quem está sentado à mesa.

    `v` é a profundidade (0 no fundo, 1 na borda de quem joga) e `u` a largura.
    """

    em_perspectiva = True
    FUNDO = 0.76  # largura da borda de trás em relação à da frente
    ALTURA = 0.8  # altura na tela em relação à largura

    def encaixar(self, area):
        mol = temas.MOLDURAS[self.ajustes.moldura % len(temas.MOLDURAS)]
        # acima do tabuleiro sobra lugar para as peças da última fileira
        largura = min(area.w, int(area.h / (self.ALTURA + 0.1)))
        self.larg, self.alt = largura, int(largura * self.ALTURA)
        self.cx = area.centerx
        self.topo = area.y + (area.h - self.alt + int(largura * 0.06)) // 2
        self.casas = 8 + 2 * mol.largura
        self.margem = mol.largura
        self.s = max(4, int(largura / self.casas))
        self.borda = int(self.s * mol.largura)
        self.moldura = pygame.Rect(self.cx - largura // 2, self.topo, largura, self.alt)
        self.area = self.moldura

    def _escala(self, v):
        return 1 / (1 + (1 / self.FUNDO - 1) * (1 - v))

    def _projetar(self, u, v):
        e = self._escala(v)
        return self.cx + (u - 0.5) * self.larg * e, self.topo + self.alt * v * e

    def _desprojetar(self, ponto):
        m = 1 / self.FUNDO - 1
        t = (ponto[1] - self.topo) / self.alt
        v = t * (1 + m) / (1 + t * m)
        u = (ponto[0] - self.cx) / (self.larg * self._escala(v)) + 0.5
        return u, v

    def _cantos(self, casa):
        col, lin = self._coluna_linha(casa)
        u0, u1 = (self.margem + col) / self.casas, (self.margem + col + 1) / self.casas
        v0, v1 = (self.margem + lin) / self.casas, (self.margem + lin + 1) / self.casas
        return [self._projetar(u0, v0), self._projetar(u1, v0), self._projetar(u1, v1), self._projetar(u0, v1)]

    def centro(self, casa):
        col, lin = self._coluna_linha(casa)
        x, y = self._projetar((self.margem + col + 0.5) / self.casas, (self.margem + lin + 0.5) / self.casas)
        return int(x), int(y)

    def retangulo(self, casa):
        xs, ys = zip(*self._cantos(casa), strict=True)
        return pygame.Rect(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))

    def tamanho(self, casa):
        lin = self._coluna_linha(casa)[1]
        return max(4, int(self.larg / self.casas * self._escala((self.margem + lin + 0.5) / self.casas)))

    def casa_em(self, ponto):
        if not self.topo <= ponto[1] < self.topo + self.alt:
            return None
        u, v = self._desprojetar(ponto)
        col, lin = math.floor(u * self.casas - self.margem), math.floor(v * self.casas - self.margem)
        return self._casa(col, lin) if 0 <= col < 8 and 0 <= lin < 8 else None

    def _chave(self):
        return super()._chave() + (self.topo, self.cx)

    def _montar(self):
        s = max(8, int(self.larg / self.casas * 1.5))
        borda = int(s * self.margem)
        quadro = self.montar_quadro(s, borda, self.ajustes.coordenadas)
        lado = quadro.get_width()
        folga, grossura = self.s, max(4, int(self.s * 0.34))
        tam = self.larg + 2 * folga, self.alt + grossura + 2 * folga
        img = pygame.Surface(tam, pygame.SRCALPHA)
        ox, oy = self.cx - self.larg // 2 - folga, self.topo - folga

        def local(u, v, desce=0):
            x, y = self._projetar(u, v)
            return x - ox, y - oy + desce

        sombra = pygame.Surface(tam, pygame.SRCALPHA)
        pygame.draw.polygon(
            sombra,
            (0, 0, 0, 150),
            [local(0, 0, grossura), local(1, 0, grossura), local(1, 1, grossura * 2), local(0, 1, grossura * 2)],
        )
        img.blit(pygame.transform.gaussian_blur(sombra, max(1, self.s // 4)), (0, 0))

        # a espessura da madeira, na borda da frente
        mol = temas.MOLDURAS[self.ajustes.moldura % len(temas.MOLDURAS)]
        tab = temas.TABULEIROS[self.ajustes.tabuleiro % len(temas.TABULEIROS)]
        cor = mol.cor if mol.material != "nenhuma" else tab.escura
        esquerda, frente = local(0, 1)
        borda_frente = pygame.Rect(esquerda, frente - grossura, self.larg, 2 * grossura)
        raio = max(2, self.s // 9)
        pygame.draw.rect(
            img,
            [int(c * 0.55) for c in cor],
            borda_frente,
            border_bottom_left_radius=raio,
            border_bottom_right_radius=raio,
        )

        for y in range(self.alt):
            u0, v = self._desprojetar((self.cx, self.topo + y + 0.5))
            largura = int(self.larg * self._escala(v))
            linha = quadro.subsurface((0, min(lado - 1, max(0, int(v * lado))), lado, 1))
            img.blit(
                pygame.transform.smoothscale(linha, (largura, 1)), (self.cx - largura // 2 - ox, self.topo + y - oy)
            )
        return img, (ox, oy)

    def pintar(self, tela, casa, cor, alfa):
        area = self.retangulo(casa).inflate(2, 2)
        veu = pygame.Surface(area.size, pygame.SRCALPHA)
        pygame.draw.polygon(veu, (*cor, alfa), [(x - area.x, y - area.y) for x, y in self._cantos(casa)])
        tela.blit(veu, area)

    def _sprite(self, tela, simbolo, ponto, s, altura, alfa):
        """Peça em pé, com a base um pouco abaixo do centro da casa."""
        estilo = self.ajustes.pecas
        tam = max(4, int(s * 1.02))
        x, base = ponto[0] - tam / 2, ponto[1] + s * 0.24
        img = arte.peca(estilo, simbolo, tam)
        if alfa < 255:
            img = img.copy()
            img.set_alpha(alfa)
        else:
            tela.blit(arte.sombra_no_chao(int(s * (1 - 0.25 * altura))), (ponto[0] - s // 2, base - s * 0.28))
        tela.blit(img, (x, base - tam * 0.9 - s * 0.3 * altura))


def criar(ajustes):
    return VisaoPerspectiva(ajustes) if ajustes.visao else Visao(ajustes)
