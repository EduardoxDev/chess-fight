"""Partidas que valem pontos: o seu rank, a escada e a escolha de como jogar."""

import pygame

from .. import arte, ranking, temas, texto
from ..partida import RANQUEADA, Partida
from .base import ACENTO_CLARO, Tela

EXPLICA = {
    "ranqueada": "Vale pontos de rank. O adversário tem rank parecido com o seu.",
    "normal": "Não mexe no rank. O adversário é escolhido pelo seu rate.",
}


def contagem(vitorias, derrotas, empates):
    partes = ((vitorias, "vitória"), (derrotas, "derrota"), (empates, "empate"))
    return "   ".join(f"{n} {nome}" if n == 1 else f"{n} {nome}s" for n, nome in partes)


class Competir(Tela):
    def __init__(self, app):
        super().__init__(app)
        self.salva = Partida.salva(RANQUEADA)
        self.modo = "ranqueada"
        self.pessoa = False  # contra outra pessoa neste computador
        self.relogio = 4
        self.nome = self.ajustes.nome_perfil or "Você"
        self.outro = next(iter(ranking.sugeridos(self.nome, self.modo)), "")
        self.campo = None  # qual nome está sendo digitado

    def mudar(self, atributo, valor):
        setattr(self, atributo, valor)
        self.campo = None

    def meu_nome(self):
        return self.nome.strip() or "Você"

    def jogar(self):
        """Continua a partida aberta; só começa outra quando não há nenhuma."""
        if self.salva:
            self.app.jogar(self.salva)
            return
        nome, outro = self.meu_nome(), self.outro.strip() if self.pessoa else ""
        if self.pessoa and (not outro or outro == nome):
            self.campo = "outro"
            return
        self.ajustes.nome_perfil = nome
        self.ajustes.salvar()
        self.app.jogar(ranking.nova_partida(self.modo, nome, outro or None, self.relogio))

    # ---------- desenho ----------
    def entrada(self, atributo, rotulo, x, y, largura):
        r = self.ret(x, y, largura, 38)
        ativo = self.campo == atributo
        self.clicavel(r, lambda: setattr(self, "campo", atributo))
        cor = ACENTO_CLARO if ativo else self.cor.linha
        pygame.draw.line(self.sup, cor, r.bottomleft, r.bottomright, max(1, self.px(3 if ativo else 1)))
        valor = getattr(self, atributo)
        cursor = "|" if ativo and pygame.time.get_ticks() % 1000 < 500 else ""
        texto.escrever(
            self.sup,
            valor + cursor if valor or ativo else rotulo,
            self.px(22),
            self.cor.texto if valor or ativo else self.cor.fraco,
            midleft=(r.x + self.px(2), r.centery),
        )

    def desenhar(self):
        self.link("Voltar", 60, 34, lambda: self.app.ir("inicio"))
        self.escrever("Competir", 60, 66, 42, titulo=True)
        perfil = ranking.perfil(self.meu_nome())
        self.meu_rank(perfil)
        self.escolhas()
        self.escada(perfil["rank"])

    def meu_rank(self, perfil):
        pontos = perfil["rank"]
        r = ranking.rank(pontos)
        self.escrever("Seu perfil", 60, 148, 16, self.cor.fraco)
        self.entrada("nome", "Seu nome", 60, 166, 280)
        self.peca_solta(self.ajustes.pecas, r.peca, 100, 222, 200)
        self.escrever(r.nome, 200, 428, 44, titulo=True, ancora="midtop")
        self.escrever(f"{pontos} pontos de rank", 200, 488, 19, ancora="midtop")
        # quanto falta para o próximo rank
        pygame.draw.rect(self.sup, self.cor.linha, self.ret(60, 532, 280, 6))
        if r.proximo:
            base = max(r.minimo, ranking.INICIAL - 200)  # o Peão começa a contar em 600, não em zero
            andado = max(0, pontos - base) / (r.proximo - base)
            pygame.draw.rect(self.sup, ACENTO_CLARO, self.ret(60, 532, 280 * min(1, andado), 6))
            proximo = ranking.rank(r.proximo).nome
            falta = f"Faltam {r.proximo - pontos} para {proximo}"
        else:
            pygame.draw.rect(self.sup, ACENTO_CLARO, self.ret(60, 532, 280, 6))
            falta = "O rank mais alto"
        self.escrever(falta, 200, 550, 16, self.cor.fraco, ancora="midtop")
        v, d, e = perfil["ranqueada"]
        self.escrever(contagem(v, d, e), 200, 594, 17, ancora="midtop")
        self.escrever(f"Rate da normal: {perfil['rate']}", 200, 624, 16, self.cor.fraco, ancora="midtop")

    def escolhas(self):
        x, largura = 420, 500
        if self.salva:
            modo = "ranqueada" if self.salva.modo == "ranqueada" else "normal"
            self.escrever("Há uma partida em andamento", x, 166, 28, titulo=True)
            contra = " contra ".join(self.salva.nome(cor) for cor in (True, False))
            y = self.paragrafo(f"Partida {modo}: {contra}.", x, 216, largura, 19)
            self.paragrafo("Termine ou desista dela para começar outra.", x, y + 8, largura, 18, self.cor.fraco)
            self.principal("Continuar partida", x, 640, 330, self.jogar)
            return
        self.opcoes(
            ["Ranqueada", "Normal"],
            0 if self.modo == "ranqueada" else 1,
            x,
            166,
            lambda i: self.mudar("modo", ["ranqueada", "normal"][i]),
            tamanho=26,
        )
        self.paragrafo(EXPLICA[self.modo], x, 214, largura, 17, self.cor.fraco)
        self.linha(x, 268, largura)
        self.escrever("Adversário", x, 284, 18, forte=True)
        self.opcoes(["Computador", "Outra pessoa"], int(self.pessoa), x, 320, lambda i: self.mudar("pessoa", bool(i)))
        if self.pessoa:
            self.entrada("outro", "Nome de quem vai jogar", x, 362, 320)
            sugeridos = ranking.sugeridos(self.meu_nome(), self.modo)[:3]
            if sugeridos:
                numero = ranking.MODOS[self.modo]
                nomes = [f"{n} ({ranking.perfil(n)[numero]})" for n in sugeridos]
                escolhido = sugeridos.index(self.outro) if self.outro in sugeridos else -1
                self.escrever("Pontos mais próximos dos seus", x, 418, 15, self.cor.fraco)
                self.opcoes(nomes, escolhido, x, 444, lambda i: self.mudar("outro", sugeridos[i]), largura, 18)
        else:
            self.paragrafo(
                "A força dele acompanha os seus pontos. Sem dica e sem desfazer.",
                x,
                366,
                largura,
                17,
                self.cor.fraco,
            )
        self.linha(x, 526, largura)
        self.escrever("Relógio", x, 542, 18, forte=True)
        self.opcoes(
            [temas.RELOGIOS[i][0] for i in ranking.RELOGIOS],
            ranking.RELOGIOS.index(self.relogio),
            x,
            578,
            lambda i: self.mudar("relogio", ranking.RELOGIOS[i]),
        )
        self.principal("Jogar", x, 640, 330, self.jogar)

    def escada(self, pontos):
        x = 990
        self.escrever("Ranks", x, 148, 16, self.cor.fraco)
        atual = ranking.rank(pontos)
        for i, r in enumerate(reversed(ranking.RANKS)):
            y = 176 + i * 84
            meu = r == atual
            if meu:
                pygame.draw.rect(self.sup, ACENTO_CLARO, self.ret(x - 16, y + 8, 4, 54))
            img = arte.peca(self.ajustes.pecas, r.peca, self.px(64))
            self.sup.blit(img, self.ret(x, y + 3, 64, 64))
            self.escrever(r.nome, x + 78, y + 10, 22, self.cor.texto if meu else self.cor.fraco, meu)
            faixa = f"{r.minimo} a {r.proximo - 1}" if r.proximo else f"{r.minimo} ou mais"
            if not r.minimo:
                faixa = f"até {r.proximo - 1}"
            self.escrever(faixa, x + 78, y + 42, 15, self.cor.fraco)
        self.paragrafo("Os pontos valem só neste computador.", x, 690, 230, 15, self.cor.fraco)

    # ---------- entrada ----------
    def evento(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if not self.clique(e.pos):
                self.campo = None
        elif e.type == pygame.TEXTINPUT and self.campo:
            setattr(self, self.campo, (getattr(self, self.campo) + e.text)[:18])
        elif e.type == pygame.KEYDOWN:
            if e.key == pygame.K_BACKSPACE and self.campo:
                setattr(self, self.campo, getattr(self, self.campo)[:-1])
            elif e.key == pygame.K_ESCAPE:
                self.app.ir("inicio")
            elif e.key == pygame.K_RETURN:
                self.jogar()
