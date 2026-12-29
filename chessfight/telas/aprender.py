"""A trilha "Aprender" e a lição praticada no tabuleiro."""

import chess
import pygame

from .. import licoes, visao
from ..partida import LETRAS
from ..visao import OURO, Visao
from .base import ACENTO_CLARO, Tela
from .interacao import ComTabuleiro

VERDE = (88, 158, 96)
AMEACA = (206, 62, 44)
ESPERA_DA_RESPOSTA = 650  # ms até o adversário responder


class Aprender(Tela):
    """Os níveis à esquerda e todas as lições do nível escolhido, cada uma com a sua posição."""

    def __init__(self, app, nivel=None):
        super().__init__(app)
        self.feitas = set(licoes.progresso()["concluidas"])
        self.proxima = licoes.proxima()
        self.nivel = licoes.achar(self.proxima)[0] if nivel is None else nivel
        self.miniaturas = {}

    def abrir(self, ident):
        self.app.ir("licao", ident=ident)

    def miniatura(self, licao, lado):
        chave = licao["id"], lado
        if chave not in self.miniaturas:
            primeiro = licoes.montar(self.nivel, licao)[0]
            v = Visao(self.ajustes)
            v.invertido = primeiro.t.turn == chess.BLACK
            v.encaixar(pygame.Rect(0, 0, lado * 2, lado * 2))
            img = pygame.Surface((lado * 2, lado * 2), pygame.SRCALPHA)
            v.fundo(img)
            v.pecas(img, primeiro.t)
            self.miniaturas[chave] = pygame.transform.smoothscale(img, (lado, lado))
        return self.miniaturas[chave]

    def desenhar(self):
        niveis = licoes.niveis()
        total = sum(len(n["licoes"]) for n in niveis)
        self.link("Voltar", 60, 34, lambda: self.app.ir("inicio"))
        self.escrever("Aprender", 60, 66, 42, titulo=True)
        feitas = sum(licao["id"] in self.feitas for _, licao in licoes.todas())
        self.escrever(f"{feitas} de {total} lições feitas", 1220, 90, 18, self.cor.fraco, ancora="topright")

        for i, nivel in enumerate(niveis):
            y = 152 + i * 66
            prontas = sum(licao["id"] in self.feitas for licao in nivel["licoes"])
            sobre = self.clicavel(self.ret(60, y, 290, 58), lambda i=i: setattr(self, "nivel", i))
            escolhido = i == self.nivel
            if escolhido:
                pygame.draw.rect(self.sup, ACENTO_CLARO, self.ret(44, y + 6, 4, 46))
            cor = self.cor.texto if escolhido or sobre else self.cor.fraco
            self.escrever(nivel["nivel"], 60, y + 4, 20, cor, escolhido)
            quantas = f"{prontas} de {len(nivel['licoes'])}"
            self.escrever(quantas, 350, y + 9, 15, self.cor.fraco, ancora="topright")
            # a barra mostra quanto do nível já foi feito
            pygame.draw.rect(self.sup, self.cor.linha, self.ret(60, y + 42, 290, 4))
            if prontas:
                pygame.draw.rect(self.sup, ACENTO_CLARO, self.ret(60, y + 42, 290 * prontas / len(nivel["licoes"]), 4))

        self.paragrafo(niveis[self.nivel]["resumo"], 60, 500, 290, 17, self.cor.fraco)

        onde, seguinte = licoes.achar(self.proxima)
        rotulo = "Continuar" if self.feitas else "Começar"
        self.principal(rotulo, 60, 670, 290, lambda: self.abrir(self.proxima))
        self.escrever(seguinte["titulo"], 205, 734, 17, ancora="midtop")
        self.escrever(niveis[onde]["nivel"], 205, 760, 15, self.cor.fraco, ancora="midtop")

        for i, licao in enumerate(niveis[self.nivel]["licoes"]):
            x, y = 400 + (i % 5) * 168, 152 + (i // 5) * 206
            r = self.ret(x, y, 144, 144)
            sobre = self.clicavel(self.ret(x, y, 150, 196), lambda i=licao["id"]: self.abrir(i))
            self.sup.blit(self.miniatura(licao, r.w), r)
            feita = licao["id"] in self.feitas
            if sobre:
                pygame.draw.rect(self.sup, ACENTO_CLARO, r.inflate(self.px(8), self.px(8)), max(2, self.px(3)))
            cor = self.cor.texto if sobre or not feita else self.cor.fraco
            fim = self.paragrafo(licao["titulo"], x, y + 148, 158, 17, cor, sobre, 1.2)
            if feita:
                self.escrever("Feita", x, fim, 15, ACENTO_CLARO, True)

    def evento(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.app.ir("inicio")
        elif e.type == pygame.KEYDOWN and e.key in (pygame.K_UP, pygame.K_DOWN):
            self.nivel = (self.nivel + (1 if e.key == pygame.K_DOWN else -1)) % len(licoes.niveis())
        elif e.type == pygame.KEYDOWN and e.key == pygame.K_RETURN:
            self.abrir(self.proxima)
        else:
            super().evento(e)


class Licao(ComTabuleiro):
    """Um passo de cada vez: ler, fazer o lance, receber a resposta e seguir."""

    def __init__(self, app, ident=None):
        super().__init__(app)
        ident = ident or licoes.proxima()
        self.nivel, self.licao = licoes.achar(ident)
        self.passos = licoes.montar(self.nivel, self.licao)
        self.visao = visao.criar(app.ajustes)
        self.indice = 0
        salvo = licoes.progresso()["passos"].get(ident, 0)
        if isinstance(salvo, int) and 0 < salvo < len(self.passos):
            self.indice = salvo
            # um passo sem posição própria continua o anterior: a volta é sempre ao começo do trecho
            while self.indice and not self.tem_posicao(self.indice):
                self.indice -= 1
        self.carregar(self.indice)

    def tem_posicao(self, i):
        return any(chave in self.passos[i].dados for chave in ("fen", "de", "partida"))

    @property
    def passo(self):
        return self.passos[self.indice]

    def carregar(self, indice):
        self.indice = indice
        passo = self.passo
        self.t = passo.t.copy()
        self.lado = self.t.turn
        # ao continuar um trecho, o tabuleiro não vira de cabeça para baixo
        if self.tem_posicao(indice):
            self.invertido = self.lado == chess.BLACK
        elif not hasattr(self, "invertido"):
            self.invertido = self.lado == chess.BLACK
        self.escolhida, self.arrastando, self.animacao, self.promovendo = None, False, None, None
        self.estado = "leitura" if passo.de_leitura else "joga"
        self.mensagem = ""
        self.dica = False
        self.mostrando = None
        self.responder_em = None
        if not (indice == 0 and self.licao["id"] in licoes.progresso()["concluidas"]):
            licoes.anotar(self.licao["id"], indice)
        else:
            licoes.anotar(self.licao["id"], concluida=True)  # revendo: continua feita

    # ---------- jogadas ----------
    def tabuleiro(self):
        return self.t

    def pode_mexer(self):
        return self.estado == "joga" and self.t.turn == self.lado and not self.promovendo

    def tentar(self, origem, alvo, animar=True):
        jogadas = [j for j in self.t.legal_moves if j.from_square == origem and j.to_square == alvo]
        if not jogadas:
            if self.t.color_at(alvo) != self.lado:
                self.mensagem = "Essa peça não pode ir para essa casa. Tente de novo."
            return False
        if jogadas[0].promotion:
            self.promovendo = origem, alvo
            self.arrastando = False
        else:
            self.mover(jogadas[0], animar)
        return True

    def mover(self, jogada, animar=True):
        passo = self.passo
        captura = self.t.is_capture(jogada)
        certa = jogada in passo.aceitos
        if not certa:
            self.mensagem = licoes.porque_nao(passo, self.t, jogada)
        if animar:
            self.animar(self.t, jogada)
        self.t.push(jogada)
        self.escolhida, self.arrastando, self.promovendo, self.mostrando, self.dica = None, False, None, None, False
        self.app.som.tocar(captura or self.t.is_check())
        if certa:
            self.estado = "certo"
            self.mensagem = passo.texto("certo")
            if passo.resposta:
                self.responder_em = pygame.time.get_ticks() + ESPERA_DA_RESPOSTA
            if self.indice == len(self.passos) - 1:
                self.concluir()
        else:
            self.estado = "errado"

    def concluir(self):
        licoes.anotar(self.licao["id"], concluida=True)
        self.app.som.fim()

    def atualizar(self, ms):
        if self.responder_em and pygame.time.get_ticks() >= self.responder_em:
            self.responder_em = None
            resposta = self.passo.resposta
            if resposta in self.t.legal_moves:
                self.animar(self.t, resposta)
                self.app.som.tocar(self.t.is_capture(resposta) or self.t.gives_check(resposta))
                self.t.push(resposta)

    # ---------- botões ----------
    def tentar_de_novo(self):
        mensagem_antes = self.dica
        self.carregar(self.indice)
        self.dica = mensagem_antes

    def pedir_dica(self):
        if self.estado == "joga":
            self.dica = True

    def mostrar_resposta(self):
        if self.estado == "joga":
            self.mostrando = self.passo.aceitos[0]
            self.dica = True

    def continuar(self):
        if self.estado not in ("certo", "leitura") or self.responder_em:
            return
        if self.indice < len(self.passos) - 1:
            self.carregar(self.indice + 1)
            return
        licoes.anotar(self.licao["id"], concluida=True)
        seguinte = self.seguinte()
        if seguinte:
            self.app.ir("licao", ident=seguinte)
        else:
            self.voltar_a_trilha()

    def seguinte(self):
        ids = [licao["id"] for _, licao in licoes.todas()]
        i = ids.index(self.licao["id"])
        return ids[i + 1] if i + 1 < len(ids) else None

    def voltar_a_trilha(self):
        self.app.ir("aprender", nivel=self.nivel)

    def anterior(self):
        if self.indice:
            i = self.indice - 1
            while i and not self.tem_posicao(i):
                i -= 1
            self.carregar(i)

    def escrito(self, jogada):
        """O lance em notação portuguesa, para a pessoa aprender a ler."""
        san = self.passo.t.san(jogada)
        return san if san.startswith("O") else "".join(LETRAS.get(c, c) for c in san)

    # ---------- desenho ----------
    def desenhar(self):
        passo = self.passo
        if self.visao.em_perspectiva != bool(self.ajustes.visao):
            self.visao = visao.criar(self.ajustes)
        v = self.visao
        v.invertido = self.invertido
        v.encaixar(self.ret(24, 40, 728, 720))
        self.painel(passo)
        v.fundo(self.sup)
        parada = not self.t.move_stack or len(self.t.move_stack) == len(passo.t.move_stack)
        if parada:
            for casa in passo.texto("casas", []):
                v.pintar(self.sup, chess.parse_square(casa), OURO, 120)
        if self.dica and self.estado == "joga":
            v.pintar(self.sup, passo.aceitos[0].from_square, (40, 108, 200), 150)
        self.pecas_em_jogo(self.t)
        if parada:
            for seta in passo.texto("setas", []):
                cor = AMEACA if passo.texto("ameaca") else VERDE
                v.seta(self.sup, chess.parse_square(seta[:2]), chess.parse_square(seta[2:]), cor)
        if self.mostrando:
            v.seta(self.sup, self.mostrando.from_square, self.mostrando.to_square, VERDE)
        if self.promovendo:
            self.escolher_promocao(self.lado, lambda tipo: self.mover(chess.Move(*self.promovendo, promotion=tipo)))

    def painel(self, passo):
        x, largura = 800, 430
        self.link("Voltar à trilha", x, 34, self.voltar_a_trilha)
        self.escrever(licoes.niveis()[self.nivel]["nivel"], x, 76, 17, self.cor.fraco)
        self.escrever(self.licao["titulo"], x, 100, 34, titulo=True)
        # um traço por passo da lição; os vermelhos já foram
        n = len(self.passos)
        vao = 6
        trecho = (largura - vao * (n - 1)) / n
        for i in range(n):
            cor = ACENTO_CLARO if i < self.indice or (i == self.indice and self.estado == "certo") else self.cor.linha
            if i == self.indice and self.estado != "certo":
                cor = self.cor.fraco
            pygame.draw.rect(self.sup, cor, self.ret(x + i * (trecho + vao), 154, trecho, 4))

        y = self.paragrafo(passo.texto("texto"), x, 176, largura, 19) + 16
        if self.estado == "joga":
            quem = "brancas" if self.lado else "pretas"
            y = self.paragrafo(f"Você joga com as {quem}.", x, y, largura, 16, self.cor.fraco) + 8
        if self.mensagem:
            certo = self.estado == "certo"
            if certo:
                lance = passo.aceitos[0] if len(passo.aceitos) == 1 else self.t.move_stack[len(passo.t.move_stack)]
                self.escrever(f"Certo: {self.escrito(lance)}", x, y, 22, VERDE, True)
                y += 34
            elif self.estado == "errado":
                self.escrever("Ainda não", x, y, 22, ACENTO_CLARO, True)
                y += 34
            y = self.paragrafo(self.mensagem, x, y, largura, 19) + 8
        if self.dica and self.estado == "joga":
            texto_da_dica = f"Dica: {passo.texto('dica')}"
            if self.mostrando:
                texto_da_dica = f"A resposta é {self.escrito(self.mostrando)}. Faça o lance da seta."
            self.paragrafo(texto_da_dica, x, y + 8, largura, 19, forte=True)

        ultimo = self.indice == len(self.passos) - 1
        if self.estado in ("certo", "leitura"):
            if not ultimo:
                rotulo = "Continuar"
            else:
                rotulo = "Próxima lição" if self.seguinte() else "Voltar à trilha"
            self.principal(rotulo, x, 662, largura, self.continuar)
        elif self.estado == "errado":
            self.principal("Tentar de novo", x, 662, largura, self.tentar_de_novo)
        if self.estado == "joga":
            self.link("Dica", x, 738, self.pedir_dica, 19)
            if not self.mostrando:
                self.link("Ver a resposta", x + 80, 738, self.mostrar_resposta, 19)
        if self.indice:
            self.link("Passo anterior", x + largura, 738, self.anterior, 19, ancora="topright")

    # ---------- entrada ----------
    def evento(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if self.promovendo:
                if not self.clique(e.pos):
                    self.promovendo, self.escolhida = None, None
                return
            if self.clique(e.pos):
                return
            casa = self.visao.casa_em(e.pos)
            if casa is not None:
                self.apertou_casa(casa)
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1:
            self.soltou(e.pos)
        elif e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                if self.promovendo:
                    self.promovendo, self.escolhida = None, None
                else:
                    self.voltar_a_trilha()
            elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_RIGHT):
                if self.estado == "errado":
                    self.tentar_de_novo()
                else:
                    self.continuar()
            elif e.key == pygame.K_LEFT:
                self.anterior()
            elif e.key == pygame.K_h:
                self.pedir_dica()
