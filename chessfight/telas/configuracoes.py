"""Todas as escolhas de visual e de jogo, com o resultado ao lado."""

import chess
import pygame

from .. import arte, temas, texto, visao
from ..ajustes import Ajustes
from ..som import BATIDAS
from ..visao import Visao
from .base import ACENTO_CLARO, Tela

ABAS = ["Conjuntos", "Tabuleiro", "Moldura", "Peças", "Fundo", "Jogo", "Som e tela"]
# posição de exemplo: abertura italiana
EXEMPLO = "r1bqk2r/pppp1ppp/2n2n2/2b1p3/2B1P3/3P1N2/PPP2PPP/RNBQK2R w KQkq - 0 5"


class Configuracoes(Tela):
    def __init__(self, app, voltar=None, aba=0):
        super().__init__(app)
        self.voltar = voltar
        self.aba = aba
        self.visao = Visao(app.ajustes)
        self.exemplo = chess.Board(EXEMPLO)
        self.miniaturas = {}

    def mudar(self, nome, valor):
        setattr(self.ajustes, nome, valor)
        if nome == "tela_cheia":
            self.app.abrir_janela()
        if nome in ("volume", "batida"):
            self.app.som.tocar()

    def concluir(self):
        self.ajustes.salvar()
        self.app.mostrar(self.voltar) if self.voltar else self.app.ir("inicio")

    def padrao(self):
        dados_da_pessoa = ("placar", "resolvidos", "nome_brancas", "nome_pretas", "nome_perfil", "versao_vista")
        novo = Ajustes(**{nome: getattr(self.ajustes, nome) for nome in dados_da_pessoa})
        cheia = self.ajustes.tela_cheia
        self.ajustes.__dict__.update(novo.__dict__)
        if cheia:
            self.app.abrir_janela()

    def desenhar(self):
        self.escrever("Configurações", 48, 26, 38, titulo=True)
        x = 590
        for i, nome in enumerate(ABAS):
            w = texto.fonte(self.px(18), True).size(nome)[0] / self.u
            self.link(nome, x, 46, lambda i=i: setattr(self, "aba", i), 18, ativo=i == self.aba)
            x += w + 22
        self.linha(590, 92, 642)

        if self.visao.em_perspectiva != bool(self.ajustes.visao):
            self.visao = visao.criar(self.ajustes)
        v = self.visao
        v.encaixar(self.ret(40, 110, 510, 510))
        v.fundo(self.sup)
        if self.ajustes.destacar_ultimo:
            v.pintar(self.sup, chess.F1, (232, 180, 62), 95)
            v.pintar(self.sup, chess.C4, (232, 180, 62), 95)
        if self.ajustes.mostrar_jogadas:
            v.marcar_destinos(self.sup, self.exemplo, chess.F3, None)
        v.pecas(self.sup, self.exemplo, erguidas={chess.F3: 0.45})

        [
            self.aba_conjuntos,
            self.aba_tabuleiro,
            self.aba_moldura,
            self.aba_pecas,
            self.aba_fundo,
            self.aba_jogo,
            self.aba_som,
        ][self.aba]()
        self.principal("Pronto", 140, 662, 310, self.concluir)
        self.link("Restaurar o padrão", 295, 742, self.padrao, 16, ancora="midtop")

    # ---------- grades com amostra ----------
    def grade(self, nomes, escolhida, ao_escolher, desenhar_amostra, colunas=4):
        largura = 642 / colunas
        altura = min(190, 670 // ((len(nomes) + colunas - 1) // colunas))
        for i, nome in enumerate(nomes):
            x, y = 590 + (i % colunas) * largura, 112 + (i // colunas) * altura
            amostra = self.ret(x, y, largura - 22, altura - 56)
            sobre = self.clicavel(self.ret(x, y, largura - 12, altura - 20), lambda i=i: ao_escolher(i))
            desenhar_amostra(i, amostra)
            if i == escolhida or sobre:
                cor = ACENTO_CLARO if i == escolhida else self.cor.fraco
                pygame.draw.rect(
                    self.sup,
                    cor,
                    amostra.inflate(self.px(10), self.px(10)),
                    max(2, self.px(3)),
                    border_radius=self.px(6),
                )
            self.escrever(
                nome,
                x + (largura - 22) / 2,
                y + altura - 46,
                16,
                self.cor.texto if i == escolhida else self.cor.fraco,
                i == escolhida,
                ancora="midtop",
            )

    def miniatura(self, chave, criar):
        chave += (self.u,)
        if chave not in self.miniaturas:
            self.miniaturas[chave] = criar()
        return self.miniaturas[chave]

    def aba_conjuntos(self):
        campos = ("tabuleiro", "moldura", "pecas", "fundo")
        atual = tuple(getattr(self.ajustes, c) for c in campos)
        escolhido = next((i for i, c in enumerate(temas.CONJUNTOS) if c[1:] == atual), -1)

        def amostra(i, r):
            def criar():
                _, tab, mol, pecas, _ = temas.CONJUNTOS[i]
                mini = Visao(Ajustes(tabuleiro=tab, moldura=mol, pecas=pecas, coordenadas=False))
                mini.encaixar(pygame.Rect(0, 0, r.h * 2, r.h * 2))
                img = pygame.Surface((r.h * 2,) * 2, pygame.SRCALPHA)
                mini.fundo(img)
                mini.pecas(img, chess.Board())
                return pygame.transform.smoothscale(img, (r.h, r.h))

            fundo = temas.FUNDOS[temas.CONJUNTOS[i][4]] or self.app.fundo_do_windows()
            pygame.draw.rect(self.sup, fundo.cor, r)
            img = self.miniatura(("conjunto", i), criar)
            self.sup.blit(img, img.get_rect(center=r.center))

        def escolher(i):
            for campo, valor in zip(campos, temas.CONJUNTOS[i][1:], strict=True):
                self.mudar(campo, valor)

        self.grade([c[0] for c in temas.CONJUNTOS], escolhido, escolher, amostra)

    def aba_tabuleiro(self):
        def amostra(i, r):
            def criar():
                tab = temas.TABULEIROS[i]
                lado = min(r.w, r.h) // 4
                img = pygame.Surface((lado * 4, lado * 4))
                for lin in range(4):
                    for col in range(4):
                        clara = (lin + col) % 2 == 0
                        tex = arte.textura(tab.material, tab.clara if clara else tab.escura, 4 if clara else 11)
                        tex = pygame.transform.smoothscale(tex, (lado * 3, lado * 6))
                        img.blit(tex, (col * lado, lin * lado), (col * lado // 2, lin * lado, lado, lado))
                return img

            img = self.miniatura(("tabuleiro", i), criar)
            self.sup.blit(img, img.get_rect(center=r.center))

        self.grade(
            [t.nome for t in temas.TABULEIROS], self.ajustes.tabuleiro, lambda i: self.mudar("tabuleiro", i), amostra
        )

    def aba_moldura(self):
        def amostra(i, r):
            def criar():
                # o canto do tabuleiro ampliado, para a moldura aparecer
                mini = Visao(Ajustes(moldura=i, tabuleiro=self.ajustes.tabuleiro, coordenadas=False))
                mini.encaixar(pygame.Rect(r.h, r.h, r.h * 3, r.h * 3))
                img = pygame.Surface((r.h * 5,) * 2, pygame.SRCALPHA)
                mini.fundo(img)
                canto = pygame.Rect(mini.moldura.topleft, r.size).move(-r.h // 14, -r.h // 14)
                return img.subsurface(canto).copy()

            self.sup.blit(self.miniatura(("moldura", i, self.ajustes.tabuleiro), criar), r)

        self.grade([m.nome for m in temas.MOLDURAS], self.ajustes.moldura, lambda i: self.mudar("moldura", i), amostra)

    def aba_pecas(self):
        tab = temas.TABULEIROS[self.ajustes.tabuleiro]

        def amostra(i, r):
            pygame.draw.rect(self.sup, tab.clara, (r.x, r.y, r.w // 2, r.h))
            pygame.draw.rect(self.sup, tab.escura, (r.x + r.w // 2, r.y, r.w - r.w // 2, r.h))
            tam = int(r.w * 0.5)
            for k, simbolo in enumerate(("n", "N")):
                img = arte.peca(i, simbolo, tam)
                self.sup.blit(img, img.get_rect(center=(r.x + r.w * (1 + 2 * k) // 4, r.centery)))

        self.grade([p.nome for p in temas.PECAS], self.ajustes.pecas, lambda i: self.mudar("pecas", i), amostra)

    def aba_fundo(self):
        chaves = list(temas.FUNDOS)

        def amostra(i, r):
            fundo = temas.FUNDOS[chaves[i]] or self.app.fundo_do_windows()
            if fundo.material == "liso":
                pygame.draw.rect(self.sup, fundo.cor, r)
            else:
                self.sup.blit(arte.textura(fundo.material, fundo.cor, 9), r, (0, 0, r.w, r.h))
            pygame.draw.rect(self.sup, fundo.linha, r, 1)
            texto.escrever(self.sup, "Sua vez", self.px(22), fundo.texto, True, True, center=r.center)

        nomes = [temas.FUNDOS[c].nome if temas.FUNDOS[c] else "Igual ao Windows" for c in chaves]
        self.grade(nomes, chaves.index(self.ajustes.fundo), lambda i: self.mudar("fundo", chaves[i]), amostra)

    # ---------- listas de opções ----------
    def linha_de_opcao(self, rotulo, atributo, valores, nomes, y):
        atual = getattr(self.ajustes, atributo)
        self.escrever(rotulo, 590, y, 19, forte=True)
        self.opcoes(
            nomes,
            valores.index(atual) if atual in valores else 0,
            902,
            y,
            lambda i: self.mudar(atributo, valores[i]),
            largura=330,
        )
        self.linha(590, y + 48, 642)

    def sim_nao(self, rotulo, atributo, y):
        self.linha_de_opcao(rotulo, atributo, [True, False], ["Sim", "Não"], y)

    def aba_jogo(self):
        self.linha_de_opcao("Visão do tabuleiro", "visao", [0, 1], ["De cima", "Perspectiva"], 592)
        self.sim_nao("Barra de vantagem", "barra_vantagem", 658)
        self.sim_nao("Coordenadas no tabuleiro", "coordenadas", 130)
        self.sim_nao("Mostrar jogadas possíveis", "mostrar_jogadas", 196)
        self.sim_nao("Destacar o último lance", "destacar_ultimo", 262)
        self.linha_de_opcao("Animação das peças", "animacao", [0, 1, 2, 3], ["Não", "Rápida", "Normal", "Lenta"], 328)
        self.sim_nao("Promover sempre a dama", "dama_automatica", 394)
        self.sim_nao("A dois, virar a cada lance", "virar_a_dois", 460)
        self.sim_nao("Confirmar desistência", "confirmar_desistencia", 526)
        self.sim_nao("Avisar peça em perigo", "avisar_perigo", 724)

    def aba_som(self):
        self.linha_de_opcao("Volume", "volume", [0, 1, 2, 3], ["Mudo", "Baixo", "Médio", "Alto"], 130)
        self.linha_de_opcao("Som da peça", "batida", list(range(len(BATIDAS))), [b[0] for b in BATIDAS], 196)
        self.sim_nao("Tela cheia (F11)", "tela_cheia", 262)
        self.sim_nao("Transição entre telas", "transicoes", 328)
        atalhos = [
            ("Setas", "rever os lances"),
            ("H", "dica"),
            ("Z", "desfazer"),
            ("M", "ligar e desligar o som"),
            ("F", "virar o tabuleiro"),
            ("Esc", "voltar ao menu"),
            ("Botão direito", "desenhar setas"),
        ]
        self.escrever("Atalhos na partida", 590, 410, 19, forte=True)
        for i, (tecla, efeito) in enumerate(atalhos):
            self.escrever(tecla, 590, 450 + i * 32, 18)
            self.escrever(efeito, 760, 450 + i * 32, 18, self.cor.fraco)

    def evento(self, e):
        if e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE:
            self.concluir()
        else:
            super().evento(e)
