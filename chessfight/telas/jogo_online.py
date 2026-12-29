"""A partida online: o mesmo tabuleiro, com o servidor mandando no jogo."""

import time

import pygame

from .. import ajustes
from ..online import protocolo
from ..online.cliente import MENSAGENS
from ..online.partida import PartidaOnline
from .base import ACENTO_CLARO
from .jogo import Jogo

SESSAO = "online.json"  # o que é preciso para voltar à partida depois de fechar o jogo


def tempo_curto(segundos):
    return f"{segundos // 60}:{segundos % 60:02d}"


class JogoOnline(Jogo):
    linhas_de_lances = 9  # sobra lugar para os avisos

    def __init__(self, app, conexao, estado):
        super().__init__(app, PartidaOnline.de(estado))
        self.conexao = conexao
        self.estado = estado
        self.minha = estado.get("voce") == "w"
        self.virado = not self.minha
        self.pendente = None  # lance enviado que o servidor ainda não confirmou
        self.caiu = False
        self.caiu_em = 0.0
        self.acabou = ""  # motivo, quando não há mais o que esperar do servidor
        self.saindo = False
        self.volta_ate = None
        self.voltou_em = 0.0
        self.anotar(estado)
        if estado.get("fim"):
            self.registrar()

    # ---------- o que chega ----------
    def atualizar(self, ms):
        while not self.conexao.eventos.empty():
            self.receber(self.conexao.eventos.get())
        self.p.correr_relogio(ms)
        if self.p.fim():
            self.promovendo, self.arrastando = None, False

    def receber(self, m):
        tipo = m.get("tipo")
        if tipo == "estado":
            self.caiu = False
            self.aplicar(m)
        elif tipo == "caiu":
            self.caiu, self.pendente = True, None
            self.caiu_em = time.monotonic()
            self.refazer()
        elif tipo == "erro":
            motivo = m.get("motivo")
            if motivo == "lance_recusado":
                self.pendente = None  # o estado que vem em seguida desfaz o lance na tela
            elif motivo in ("sala_vencida", "outra_janela", "versao_antiga", "versao_nova"):
                self.acabou = MENSAGENS[motivo]
                if motivo == "sala_vencida":
                    ajustes.gravar(SESSAO, {})

    def anotar(self, estado):
        self.marcar_aberta(not estado["fim"])
        outro = 1 if self.minha else 0
        falta = estado.get("volta_em")
        antes = self.volta_ate
        self.volta_ate = time.monotonic() + falta if isinstance(falta, int) else None
        if antes and self.volta_ate is None and estado["conectado"][outro]:
            self.voltou_em = time.monotonic()

    def marcar_aberta(self, aberta):
        """A tela "Jogar online" só oferece voltar para uma partida que não acabou."""
        sessao = ajustes.ler(SESSAO, {})
        if sessao.get("codigo") == self.estado.get("codigo") and sessao.get("aberta", True) != aberta:
            ajustes.gravar(SESSAO, {**sessao, "aberta": aberta})

    def aplicar(self, estado):
        try:
            nova = PartidaOnline.de(estado)
        except ValueError:
            self.acabou = MENSAGENS["invalido"]
            return
        revanche = estado.get("partida") != self.estado.get("partida")
        # o fim que vale é o do servidor: um mate meu ainda a caminho não conta como já visto
        antes, tinha_fim = self.p, bool(self.estado.get("fim"))
        lances = len(nova.t.move_stack)
        if self.pendente and not revanche and not nova.fim() and lances == self.pendente[1]:
            nova.jogar(nova.t.parse_uci(self.pendente[0]))  # ainda a caminho: segue na tela
        else:
            self.pendente = None
        self.estado, self.p = estado, nova
        self.minha = estado.get("voce") == "w"
        if revanche:
            self.limpar()
            self.vendo, self.saindo, tinha_fim = None, False, False
            self.virado = not self.minha
        elif nova.t.move_stack != antes.t.move_stack:
            self.escolhida, self.arrastando, self.promovendo, self.animacao = None, False, None, None
            if len(nova.t.move_stack) == len(antes.t.move_stack) + 1:
                anterior = nova.posicao(lances - 1)
                jogada = nova.t.peek()
                if self.vendo is None:
                    self.animar(anterior, jogada)
                self.app.som.tocar(anterior.is_capture(jogada) or nova.t.is_check())
        self.anotar(estado)
        if estado.get("fim") and not tinha_fim:
            self.confirmar = self.saindo = False
            self.app.som.fim()
            self.registrar()

    def refazer(self):
        """Volta a tela ao último estado que o servidor confirmou."""
        self.p = PartidaOnline.de(self.estado)
        self.limpar()

    def registrar(self):
        """Uma vez por partida, mesmo que o jogo seja fechado e aberto de novo."""
        if self.p.fim()[0] == "Partida cancelada":
            return
        sessao = ajustes.ler(SESSAO, {})
        if sessao.get("codigo") != self.estado.get("codigo") or sessao.get("registrada") == self.estado.get("partida"):
            return
        self.p.registrar()
        ajustes.gravar(SESSAO, {**sessao, "registrada": self.estado.get("partida")})

    # ---------- ações ----------
    def pode_mexer(self):
        return (
            self.vendo is None
            and not self.p.fim()
            and self.p.t.turn == self.minha
            and not (self.caiu or self.pendente or self.acabou)
        )

    def jogar(self, jogada, animar=True):
        if not self.pode_mexer():
            self.limpar()
            return
        n = len(self.p.t.move_stack)
        if not self.conexao.enviar({"tipo": "lance", "lance": jogada.uci(), "n": n}):
            self.limpar()
            return
        captura = self.p.t.is_capture(jogada)
        self.limpar()
        if animar:
            self.animar(self.p.t, jogada)
        self.pendente = jogada.uci(), n
        self.p.jogar(jogada)
        self.app.som.tocar(captura or self.p.t.is_check())

    def ajuda_permitida(self):
        return False

    def virar_sozinho(self):
        return False

    def contar_no_placar(self):
        """Partida online não conta no placar nem no rank deste computador."""

    def desistir(self):
        if self.p.fim() or self.caiu or self.acabou:
            return
        if self.ajustes.confirmar_desistencia and not self.confirmar:
            self.confirmar = True
            return
        self.confirmar = False
        self.conexao.enviar({"tipo": "desistir"})

    def empatar(self):
        self.conexao.enviar({"tipo": "empate"})

    def recusar(self):
        self.conexao.enviar({"tipo": "recusar"})

    def pedi_revanche(self):
        return self.cor_de(self.estado.get("revanche", [False, False]), minha=True)

    def revanche(self):
        if not self.pedi_revanche():
            self.conexao.enviar({"tipo": "revanche", "partida": self.estado["partida"]})

    def sair_para_menu(self):
        """No meio do jogo pede um segundo clique: quem sai tem um prazo para voltar."""
        terminou = bool(self.p.fim() or self.acabou)
        if not terminou and not self.saindo:
            self.saindo = True
            return
        # só esquece a sala quando o servidor confirmou o fim; a janela substituída não apaga a da outra
        if self.estado.get("fim") and self.acabou != MENSAGENS["outra_janela"]:
            ajustes.gravar(SESSAO, {})
        self.conexao.fechar(despedida=terminou, esperar=0.3)
        self.app.ir("inicio")

    # ---------- desenho ----------
    def cor_de(self, lista, minha=False):
        return lista[0 if self.minha == minha else 1]

    def outro_nome(self):
        return self.p.nome(not self.minha)

    def painel(self):
        p, x = self.p, 778
        fim = p.fim()
        self.link("Menu", x, 24, self.sair_para_menu, 18, ativo=self.saindo)
        rotulo_som = "Desligar som" if self.ajustes.volume else "Ligar som"
        self.link(rotulo_som, 1060, 24, self.alternar_som, 18, ancora="topright")

        if fim:
            situacao, detalhe = "Fim de jogo", fim[1]
        else:
            situacao = "Sua vez" if p.t.turn == self.minha else "Vez do adversário"
            detalhe = "Rei em xeque" if p.t.is_check() else f"Lance {p.t.fullmove_number}"
        if self.vendo is not None:
            situacao, detalhe = "Revendo", f"Posição após {self.vendo} de {len(p.notas)} meios-lances"
        self.escrever(situacao, x, 66, 38, titulo=True)
        self.escrever(f"Sala {self.estado.get('codigo', '')}", 1226, 118, 18, self.cor.fraco, ancora="topright")
        self.escrever(detalhe, x, 118, 18, ACENTO_CLARO if p.t.is_check() and not fim else self.cor.fraco)
        self.linha(x, 156, 448)
        self.lista_de_lances(x, 170)
        self.avisos(x, 468, fim)

        self.linha(x, 532, 448)
        colunas = [x + i * 112 for i in range(4)]
        revisao = (("Início", 0), ("Anterior", self.lance_visto() - 1), ("Próximo", self.lance_visto() + 1))
        for cx, (rotulo, alvo) in zip(colunas, (*revisao, ("Atual", len(p.notas))), strict=True):
            self.link(rotulo, cx, 548, lambda alvo=alvo: self.ver(alvo), 18, apagado=not p.notas)
        self.linha(x, 592, 448)

        if fim or self.acabou:
            self.acoes_do_fim(x, colunas)
        else:
            self.link("Virar", colunas[2], 612, lambda: setattr(self, "virado", not self.virado), 18)
            self.link("3D" if not self.ajustes.visao else "2D", colunas[3], 612, self.trocar_visao, 18)
            rotulo = "Confirmar?" if self.confirmar else "Desistir"
            self.link(rotulo, colunas[0], 612, self.desistir, 18, ativo=self.confirmar, apagado=self.caiu)
            oferta = self.estado.get("empate")
            self.link("Propor empate", colunas[0], 652, self.empatar, 18, apagado=bool(oferta) or self.caiu)
            self.link("Salvar partida", colunas[2], 652, self.salvar_pgn, 18, apagado=not p.notas)
        if self.aviso[0] and pygame.time.get_ticks() - self.aviso[1] < 5000:
            self.escrever(self.aviso[0], x, 732, 15, self.cor.fraco)

    def acoes_do_fim(self, x, colunas):
        e = self.estado
        saiu = self.cor_de(e.get("saiu", [False, False]))
        if self.p.fim() and not (saiu or self.acabou or self.caiu):
            if self.pedi_revanche():
                self.escrever("Esperando a resposta...", x, 628, 19, self.cor.fraco)
            else:
                pediu = self.cor_de(e.get("revanche", [False, False]))
                self.principal("Aceitar revanche" if pediu else "Pedir revanche", x, 612, 448, self.revanche)
        elif saiu:
            self.escrever(f"{self.outro_nome()} saiu da sala.", x, 628, 19, self.cor.fraco)
        self.link("Sair da sala", colunas[0], 692, self.sair_para_menu, 18)
        self.link("Salvar partida", colunas[2], 692, self.salvar_pgn, 18, apagado=not self.p.notas)

    def avisos(self, x, y, fim):
        """O que a pessoa precisa saber agora; um de cada vez, o mais urgente primeiro."""
        nome, oferta = self.outro_nome(), self.estado.get("empate")
        minha = "w" if self.minha else "b"
        conectado = self.cor_de(self.estado.get("conectado", [True, True]))
        if self.acabou:
            self.paragrafo(self.acabou, x, y, 448, 18, ACENTO_CLARO, True)
        elif self.caiu and not fim:
            self.escrever("Sem conexão. Tentando voltar...", x, y, 19, ACENTO_CLARO, True)
            resta = max(0, int(self.caiu_em + protocolo.PRAZO_VOLTA - time.monotonic()))
            self.escrever(f"Você tem {tempo_curto(resta)} para não perder a partida.", x, y + 30, 17)
        elif self.caiu:
            self.escrever("Sem conexão. Tentando voltar...", x, y, 19, ACENTO_CLARO, True)
        elif self.saindo:
            self.escrever("Clique em Menu de novo para sair.", x, y, 19, ACENTO_CLARO, True)
            relogio = " O relógio não para." if self.p.relogio else ""
            self.escrever(f"Terá {tempo_curto(protocolo.PRAZO_VOLTA)} para voltar.{relogio}", x, y + 30, 17)
        elif not fim and not conectado and self.volta_ate:
            resta = max(0, int(self.volta_ate - time.monotonic() + 0.99))
            self.escrever(f"{nome} caiu.", x, y, 19, ACENTO_CLARO, True)
            self.escrever(f"Tem {tempo_curto(resta)} para voltar, ou você vence.", x, y + 30, 17)
        elif not fim and oferta and oferta != minha:
            self.escrever(f"{nome} propõe empate.", x, y, 19, forte=True)
            self.link("Aceitar", x, y + 30, self.empatar, 19, ativo=True)
            self.link("Recusar", x + 112, y + 30, self.recusar, 19)
        elif not fim and oferta:
            self.escrever("Proposta de empate enviada.", x, y, 18, self.cor.fraco)
        elif time.monotonic() - self.voltou_em < 5:
            self.escrever(f"{nome} voltou.", x, y, 19, forte=True)
        elif fim and self.cor_de(self.estado.get("revanche", [False, False])):
            self.escrever(f"{nome} quer revanche.", x, y, 19, forte=True)

    def evento(self, e):
        antes = self.saindo
        super().evento(e)
        if antes and self.saindo and e.type == pygame.MOUSEBUTTONDOWN:
            self.saindo = False  # clicou em outro lugar: desistiu de sair
