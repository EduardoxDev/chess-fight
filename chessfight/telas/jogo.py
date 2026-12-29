"""A partida na tela: tabuleiro, jogadores, lances e ações."""

import threading

import chess
import pygame

from .. import motor, ranking, temas, texto, visao
from ..partida import destino, em_perigo
from .base import ACENTO, ACENTO_CLARO
from .interacao import ComTabuleiro


class Jogo(ComTabuleiro):
    linhas_de_lances = 11

    def __init__(self, app, partida):
        super().__init__(app)
        self.p = partida
        self.visao = visao.criar(app.ajustes)
        self.nota = None, 0  # (posição avaliada, vantagem das brancas)
        self.virado = partida.contra_computador and not partida.humano
        self.vendo = None  # meio-lance em revisão; None = posição atual
        self.pedido = 0  # muda para descartar respostas antigas do computador
        self.pensando = False
        self.parar = threading.Event()
        self.resposta = None
        self.dica = None
        self.aviso = "", 0
        self.volume_anterior = app.ajustes.volume or 2
        self.variacao = {}  # pontos antes e depois, numa partida que vale
        self.limpar()

    def limpar(self):
        self.escolhida = None
        self.arrastando = False
        self.promovendo = None
        self.animacao = None
        self.marcas = []  # setas e círculos do botão direito
        self.origem_marca = None
        self.confirmar = False

    def descartar_busca(self):
        self.pedido += 1
        self.parar.set()  # a busca antiga para de gastar o processador
        self.parar = threading.Event()
        self.pensando = False
        self.resposta = None
        self.dica = None

    # ---------- jogadas ----------
    def jogar(self, jogada, animar=True):
        if self.p.fim():  # o tempo pode acabar com a promoção aberta ou a peça na mão
            self.limpar()
            return
        t = self.p.t
        captura = t.is_capture(jogada)
        self.descartar_busca()
        self.limpar()
        self.vendo = None
        if animar:
            self.animar(t, jogada)
        self.p.jogar(jogada)
        self.app.som.tocar(captura or t.is_check())
        if self.p.fim():
            self.app.som.fim()
        self.p.guardar()
        self.contar_no_placar()

    def tentar(self, origem, alvo, animar=True):
        t = self.p.t
        legais = [j for j in t.legal_moves if j.from_square == origem]
        jogadas = [j for j in legais if j.to_square == alvo]
        if not jogadas and t.chess960:  # roque: vale clicar na casa onde o rei vai parar
            jogadas = [j for j in legais if t.is_castling(j) and destino(t, j) == alvo]
        if not jogadas:
            return False
        if jogadas[0].promotion and not self.ajustes.dama_automatica:
            self.promovendo = origem, alvo
            self.arrastando = False
        else:
            self.jogar(jogadas[-1] if not jogadas[0].promotion else chess.Move(origem, alvo, chess.QUEEN), animar)
        return True

    def virar_sozinho(self):
        """A dois no mesmo computador, o tabuleiro gira para quem joga (se a pessoa pedir)."""
        return not self.p.contra_computador and self.ajustes.virar_a_dois

    def ajuda_permitida(self):
        """Valendo pontos não há dica, desfazer, barra de vantagem nem aviso de perigo."""
        return not self.p.modo

    def forca_do_computador(self, tipo):
        """(profundidade, segundos, erro) da busca."""
        if tipo == "dica":
            return temas.NIVEIS[3][1:]
        if not self.p.modo:
            return temas.NIVEIS[self.p.nivel][1:]
        profundidade, segundos, erro = ranking.forca(self.p.forca)
        return profundidade, min(segundos, self.p.tempo[self.p.t.turn] / 25_000 + 0.1), erro

    def pensar(self, tipo):
        nivel = self.forca_do_computador(tipo)
        copia, pedido, parar = self.p.t.copy(), self.pedido, self.parar
        self.pensando = True

        def trabalho():
            jogada = motor.escolher(copia, *nivel, parar=parar)
            if pedido == self.pedido:
                self.resposta = pedido, tipo, jogada

        threading.Thread(target=trabalho, daemon=True).start()

    def atualizar(self, ms):
        self.p.correr_relogio(ms)
        if self.p.fim():
            self.promovendo, self.arrastando = None, False
        if self.resposta:
            pedido, tipo, jogada = self.resposta
            self.resposta = None
            if pedido == self.pedido and not self.p.fim():
                self.pensando = False
                if tipo == "dica":
                    self.dica = jogada
                else:
                    self.jogar(jogada)
        if self.p.vez_do_computador() and not self.pensando and not self.animacao:
            self.pensar("lance")
        self.contar_no_placar()

    def contar_no_placar(self):
        fim = self.p.fim()
        if not fim or self.p.contada:
            return
        self.p.contada = True
        self.p.guardar()
        self.p.registrar()
        if self.p.modo:
            self.variacao = ranking.registrar(self.p)
        elif self.p.contra_computador:
            numeros = self.ajustes.placar.setdefault(str(self.p.nivel), [0, 0, 0])
            numeros[2 if fim[2] is None else 0 if fim[2] == self.p.humano else 1] += 1
            self.ajustes.salvar()

    # ---------- ações do painel ----------
    def lance_visto(self):
        return len(self.p.notas) if self.vendo is None else self.vendo

    def ver(self, lance):
        lance = max(0, min(len(self.p.notas), lance))
        self.vendo = None if lance == len(self.p.notas) else lance
        self.escolhida, self.animacao, self.dica = None, None, None
        self.promovendo, self.arrastando = None, False

    def desfazer(self):
        if not self.ajuda_permitida():
            return
        self.descartar_busca()
        self.p.desfazer()
        self.limpar()
        self.vendo = None
        self.p.guardar()

    def pedir_dica(self):
        if not self.pensando and self.pode_mexer() and self.ajuda_permitida():
            self.pensar("dica")

    def desistir(self):
        if self.ajustes.confirmar_desistencia and not self.confirmar:
            self.confirmar = True
            return
        self.descartar_busca()
        self.p.desistir()
        self.limpar()
        self.contar_no_placar()

    def alternar_som(self):
        if self.ajustes.volume:
            self.volume_anterior, self.ajustes.volume = self.ajustes.volume, 0
        else:
            self.ajustes.volume = self.volume_anterior
            self.app.som.tocar()
        self.ajustes.salvar()

    def trocar_visao(self):
        self.ajustes.visao = 1 - self.ajustes.visao

    def empatar(self):
        self.p.empatar()
        self.limpar()
        self.contar_no_placar()

    def salvar_pgn(self):
        try:
            destino = self.p.exportar_pgn()
            self.aviso = f"Salva em Documentos\\ChessFight\\{destino.name}", pygame.time.get_ticks()
        except OSError as erro:
            self.aviso = f"Não deu para salvar: {erro.strerror}", pygame.time.get_ticks()

    def revanche(self):
        from ..partida import Partida

        p = self.p
        if p.contra_computador:
            humano = not p.humano
            nomes = (p.nomes[1], p.nomes[0])
        else:
            humano, nomes = p.humano, (p.nomes[1], p.nomes[0])
        inicio = p.t.root()
        self.app.jogar(Partida(p.contra_computador, p.nivel, humano, p.relogio, nomes, inicio.fen(), inicio.chess960))

    def sair_para_menu(self):
        self.descartar_busca()
        self.p.guardar()
        self.app.ir("inicio")

    # ---------- desenho ----------
    def tabuleiro(self):
        return self.p.t

    def pode_mexer(self):
        return self.vendo is None and not self.p.vez_do_computador() and not self.p.fim()

    def desenhar(self):
        p = self.p
        t = p.t if self.vendo is None else p.posicao(self.vendo)
        if self.visao.em_perspectiva != bool(self.ajustes.visao):
            self.visao = visao.criar(self.ajustes)
        v = self.visao
        v.invertido = self.virado
        if self.virar_sozinho() and not self.animacao:
            v.invertido = self.virado != (p.t.turn == chess.BLACK)
        v.encaixar(self.ret(34 if self.ajustes.barra_vantagem else 24, 62, 728, 676))
        self.painel()
        baixo = chess.BLACK if v.invertido else chess.WHITE
        v.fundo(self.sup)
        self.jogador(not baixo, 12)  # depois do tabuleiro, para a sombra não cobrir
        self.jogador(baixo, 742)
        self.pecas_em_jogo(t)
        if self.ajustes.avisar_perigo and self.ajuda_permitida() and self.pode_mexer():
            for casa in em_perigo(t):
                v.seta(self.sup, casa, casa, (214, 72, 48))
        for de, para in self.marcas:
            v.seta(self.sup, de, para)
        if self.dica and self.vendo is None:
            v.seta(self.sup, self.dica.from_square, self.dica.to_square, (40, 108, 200))
        if self.ajustes.barra_vantagem and self.ajuda_permitida():
            self.barra(t, baixo)
        if p.fim() and not self.animacao and self.vendo is None:
            self.faixa_final()
        if self.promovendo:
            self.escolher_promocao(p.t.turn, lambda tipo: self.jogar(chess.Move(*self.promovendo, promotion=tipo)))

    def barra(self, t, baixo):
        """Quem está melhor na posição, segundo o computador."""
        chave = t.fen()
        if self.nota[0] != chave:
            fim = t.outcome()
            self.nota = chave, motor.avaliar(t) if fim is None else {True: 9999, False: -9999, None: 0}[fim.winner]
        nota = self.nota[1]
        fracao = max(0.03, min(0.97, 0.5 + nota / 2000))
        if baixo == chess.BLACK:
            fracao = 1 - fracao
        r = self.ret(14, 62, 14, 676)
        claro, escuro = (238, 232, 220), (52, 44, 38)
        embaixo, emcima = (claro, escuro) if baixo else (escuro, claro)
        pygame.draw.rect(self.sup, emcima, r, border_radius=self.px(4))
        parte = pygame.Rect(r.x, 0, r.w, int(r.h * fracao))
        parte.bottom = r.bottom
        pygame.draw.rect(self.sup, embaixo, parte, border_radius=self.px(4))
        pygame.draw.rect(self.sup, self.cor.linha, r, 1, border_radius=self.px(4))
        valor = "mate" if abs(nota) > 5000 else f"{nota / 100:+.1f}".replace(".", ",")
        self.escrever(valor, 21, 744, 13, self.cor.fraco, ancora="midtop")

    def jogador(self, cor, y):
        p, lance = self.p, self.lance_visto()
        r = self.escrever(p.nome(cor), 66, y + 22, 22, titulo=True, ancora="midleft")
        if p.t.turn == cor and not p.fim():
            pygame.draw.rect(self.sup, ACENTO_CLARO, (r.x, r.bottom, r.w, max(2, self.px(3))))
        tiradas = p.capturadas(cor, lance)
        x = (r.right - self.x0) / self.u + 18
        if tiradas:
            # o espaço até o relógio é fixo: com nome comprido as peças se encostam mais
            passo = max(3, min(19, (520 - x) / max(1, len(tiradas) - 1)))
            faixa = self.ret(x, y + 7, passo * (len(tiradas) - 1) + 40, 32)
            pygame.draw.rect(self.sup, (206, 186, 152), faixa, border_radius=faixa.h // 2)
            for i, peca in enumerate(tiradas):
                self.peca_solta(self.ajustes.pecas, peca.symbol(), x + 5 + i * passo, y + 8, 30)
            x += passo * (len(tiradas) - 1) + 52
        outras = p.capturadas(not cor, lance)
        vantagem = sum(motor.VALOR[q.piece_type] // 100 for q in tiradas) - sum(
            motor.VALOR[q.piece_type] // 100 for q in outras
        )
        if vantagem > 0:
            self.escrever(f"+{vantagem}", x, y + 22, 17, self.cor.fraco, True, ancora="midleft")
        if p.relogio:
            self.relogio(cor, y)

    def relogio(self, cor, y):
        ms = self.p.tempo[cor]
        segundos = ms // 1000
        visor = f"{segundos // 60}:{segundos % 60:02d}" if ms >= 10_000 else f"0:0{segundos}.{ms % 1000 // 100}"
        correndo = self.p.t.turn == cor and self.p.notas and not self.p.fim()
        caixa = self.ret(596, y + 3, 126, 40)
        if correndo:
            pygame.draw.rect(self.sup, ACENTO, caixa, border_radius=self.px(6))
        else:
            pygame.draw.rect(self.sup, self.cor.linha, caixa, max(1, self.px(1)), border_radius=self.px(6))
        tinta = (255, 248, 240) if correndo else self.cor.texto
        texto.escrever(self.sup, visor, self.px(26), tinta, True, center=caixa.center)

    def painel(self):
        p, x = self.p, 778
        fim = p.fim()
        self.link("Menu", x, 24, self.sair_para_menu, 18)
        rotulo_som = "Desligar som" if self.ajustes.volume else "Ligar som"
        self.link(rotulo_som, 1060, 24, self.alternar_som, 18, ancora="topright")
        if not p.modo or fim:  # abrir outra tela pararia o relógio de uma partida que vale
            self.link(
                "Configurações", 1226, 24, lambda: self.app.ir("configuracoes", voltar=self), 18, ancora="topright"
            )

        if fim:
            situacao, detalhe = "Fim de jogo", fim[1]
        else:
            if self.pensando:
                situacao = "Pensando" + "." * (pygame.time.get_ticks() // 350 % 4)
            elif p.contra_computador:
                situacao = "Sua vez" if p.t.turn == p.humano else "Vez do computador"
            else:
                situacao = f"Vez das {'brancas' if p.t.turn else 'pretas'}"
            detalhe = "Rei em xeque" if p.t.is_check() else f"Lance {p.t.fullmove_number}"
        if self.vendo is not None:
            situacao, detalhe = "Revendo", f"Posição após {self.vendo} de {len(p.notas)} meios-lances"
        self.escrever(situacao, x, 66, 38, titulo=True)
        if p.modo:
            self.pontos(p, fim)
        self.escrever(detalhe, x, 118, 18, ACENTO_CLARO if p.t.is_check() and not fim else self.cor.fraco)
        self.linha(x, 156, 448)
        self.lista_de_lances(x, 170)

        self.linha(x, 532, 448)
        colunas = [x + i * 112 for i in range(4)]
        revisao = (("Início", 0), ("Anterior", self.lance_visto() - 1), ("Próximo", self.lance_visto() + 1))
        for cx, (rotulo, alvo) in zip(colunas, (*revisao, ("Atual", len(p.notas))), strict=True):
            self.link(rotulo, cx, 548, lambda alvo=alvo: self.ver(alvo), 18, apagado=not p.notas)
        self.linha(x, 592, 448)

        if fim and p.modo:
            self.principal("Voltar a competir", x, 612, 448, lambda: self.app.ir("competir"))
        elif fim:
            self.principal("Revanche", x, 612, 448, self.revanche)
            self.link("Nova partida", colunas[0], 692, lambda: self.app.ir("nova"), 18)
        else:
            if self.ajuda_permitida():
                self.link("Dica", colunas[0], 612, self.pedir_dica, 18, apagado=p.vez_do_computador())
                self.link("Desfazer", colunas[1], 612, self.desfazer, 18, apagado=not p.notas)
            self.link("Virar", colunas[2], 612, lambda: setattr(self, "virado", not self.virado), 18)
            self.link("3D" if not self.ajustes.visao else "2D", colunas[3], 612, self.trocar_visao, 18)
            rotulo = "Confirmar?" if self.confirmar else "Desistir"
            self.link(rotulo, colunas[0], 652, self.desistir, 18, ativo=self.confirmar)
            if not p.contra_computador:
                self.link("Empate", colunas[1], 652, self.empatar, 18)
        linha_salvar = 692 if fim else 652
        self.link("Salvar partida", colunas[2], linha_salvar, self.salvar_pgn, 18, apagado=not p.notas)
        if self.aviso[0] and pygame.time.get_ticks() - self.aviso[1] < 5000:
            self.escrever(self.aviso[0], x, 732, 15, self.cor.fraco)

    def pontos(self, p, fim):
        """O que está valendo e, no fim, quanto cada um ganhou ou perdeu."""
        nome = "Ranqueada" if p.modo == "ranqueada" else "Normal"
        if not fim or not self.variacao:
            self.escrever(nome, 1226, 82, 18, self.cor.fraco, ancora="topright")
            return
        for i, (quem, (antes, depois)) in enumerate(self.variacao.items()):
            escrito = f"{quem}: {antes} para {depois}" if len(self.variacao) > 1 else f"{antes} para {depois}"
            self.escrever(escrito, 1226, 74 + i * 26, 19, ancora="topright", forte=True)
        if p.modo == "ranqueada" and len(self.variacao) == 1:
            ((antes, depois),) = self.variacao.values()
            novo, velho = ranking.rank(depois), ranking.rank(antes)
            if novo != velho:
                verbo = "Subiu" if depois > antes else "Desceu"
                self.escrever(f"{verbo} para {novo.nome}", 1226, 104, 18, ACENTO_CLARO, True, ancora="topright")

    def lista_de_lances(self, x, y):
        pares = [self.p.notas[i : i + 2] for i in range(0, len(self.p.notas), 2)]
        if not pares:
            self.escrever("Clique ou arraste uma peça", x, y, 18, self.cor.fraco)
            self.escrever("Botão direito desenha setas", x, y + 30, 18, self.cor.fraco)
            return
        cabem, visto = self.linhas_de_lances, self.lance_visto()
        primeiro = max(0, min((visto - 1) // 2 - cabem + 1, len(pares) - cabem))
        for linha, par in enumerate(pares[primeiro : primeiro + cabem]):
            n, ly = primeiro + linha, y + linha * 32
            self.escrever(str(n + 1), x + 32, ly, 19, self.cor.fraco, ancora="topright")
            for k, nota in enumerate(par):
                meio = n * 2 + k + 1
                self.link(nota, x + 62 + k * 170, ly, lambda meio=meio: self.ver(meio), 19, ativo=meio == visto)

    def faixa_final(self):
        area, s = self.visao.area, self.visao.s
        faixa = pygame.Surface((area.w, int(s * 2)), pygame.SRCALPHA)
        faixa.fill((22, 13, 8, 220))
        r = faixa.get_rect(center=area.center)
        self.sup.blit(faixa, r)
        for y in (r.y, r.bottom):
            pygame.draw.line(self.sup, (196, 158, 100), (r.x, y), (r.right, y), max(1, s // 40))
        titulo, detalhe, _ = self.p.fim()
        texto.escrever(
            self.sup, titulo, int(s * 0.76), (240, 226, 198), False, True, center=(r.centerx, r.y + s * 0.76)
        )
        texto.escrever(self.sup, detalhe, int(s * 0.3), (214, 193, 156), center=(r.centerx, r.y + s * 1.5))

    # ---------- entrada ----------
    def apertou(self, ponto):
        if self.promovendo:
            if not self.clique(ponto):
                self.limpar()
            return
        self.marcas = []
        casa = self.visao.casa_em(ponto)
        if casa is None or any(area.collidepoint(ponto) for area, _ in self.areas):
            if not self.clique(ponto):
                self.confirmar = False
            return
        self.confirmar = False
        self.apertou_casa(casa)

    def evento(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN:
            if e.button == 1:
                self.apertou(e.pos)
            elif e.button == 3:
                self.origem_marca = self.visao.casa_em(e.pos)
                self.escolhida, self.arrastando = None, False
        elif e.type == pygame.MOUSEBUTTONUP:
            if e.button == 1:
                self.soltou(e.pos)
            elif e.button == 3 and self.origem_marca is not None:
                destino = self.visao.casa_em(e.pos)
                if destino is not None:
                    marca = self.origem_marca, destino
                    self.marcas.remove(marca) if marca in self.marcas else self.marcas.append(marca)
                self.origem_marca = None
        elif e.type == pygame.MOUSEWHEEL:
            self.ver(self.lance_visto() - e.y)
        elif e.type == pygame.KEYDOWN:
            teclas = {
                pygame.K_LEFT: lambda: self.ver(self.lance_visto() - 1),
                pygame.K_RIGHT: lambda: self.ver(self.lance_visto() + 1),
                pygame.K_HOME: lambda: self.ver(0),
                pygame.K_END: lambda: self.ver(len(self.p.notas)),
                pygame.K_ESCAPE: self.limpar if self.promovendo else self.sair_para_menu,
                pygame.K_h: self.pedir_dica,
                pygame.K_m: self.alternar_som,
                pygame.K_z: self.desfazer,
                pygame.K_f: lambda: setattr(self, "virado", not self.virado),
            }
            if e.key in teclas:
                teclas[e.key]()
