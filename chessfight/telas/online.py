"""Jogar online: criar uma sala ou entrar com o código, e esperar o amigo."""

import time

import chess
import pygame

from .. import ajustes, temas, texto, visao
from ..online import protocolo
from ..online.cliente import MENSAGENS, Conexao, endereco_do_servidor
from ..online.partida import PartidaOnline
from .base import ACENTO_CLARO, Tela
from .jogo_online import SESSAO, JogoOnline

CORES = ["w", "b", "sorteio"]
VARIANTES = ["classico", "960"]


class Online(Tela):
    def __init__(self, app):
        super().__init__(app)
        self.url = endereco_do_servidor()
        self.aba = 0  # 0 criar, 1 entrar
        self.codigo = ""
        self.campo = None
        self.conexao = None
        self.esperando = None  # estado da sala criada, à espera do amigo
        self.voltando = False
        self.mensagem = ""
        self.desde = 0.0
        self.copiado = 0.0
        self.trocar_mesmo = self.esquecer_mesmo = False  # segundo clique para largar uma partida aberta
        self.visao = visao.criar(app.ajustes)
        sessao = ajustes.ler(SESSAO, {})
        # o endereço tem de ser o mesmo: a chave da sala não vai para outro servidor
        minha = self.url and sessao.get("url") == self.url and sessao.get("codigo") and sessao.get("aberta", True)
        self.sessao = sessao if minha else None

    # ---------- ações ----------
    def nome(self):
        return protocolo.limpar_nome(self.ajustes.nome_online or "Jogador")

    def ligar(self, pedido):
        self.mensagem, self.campo = "", None
        self.ajustes.salvar()
        self.conexao = Conexao(self.url, pedido)
        self.desde = time.monotonic()
        self.conexao.start()

    def pode_trocar(self):
        if not self.sessao or self.trocar_mesmo:
            return True
        self.trocar_mesmo = True
        self.mensagem = (
            f"Você tem uma partida aberta na sala {self.sessao['codigo']}. "
            "Clique de novo para começar outra e não voltar mais a ela."
        )
        return False

    def criar(self):
        if not self.pode_trocar():
            return
        a = self.ajustes
        self.ligar(
            {
                "tipo": "criar",
                "nome": self.nome(),
                "relogio": a.online_relogio,
                "cor": CORES[a.online_cor % len(CORES)],
                "variante": VARIANTES[a.online_variante % len(VARIANTES)],
            }
        )

    def entrar(self):
        if len(self.codigo) != protocolo.TAMANHO_CODIGO:
            self.mensagem = f"O código tem {protocolo.TAMANHO_CODIGO} letras e números."
            self.campo = "codigo"
            return
        if not self.pode_trocar():
            return
        self.ligar({"tipo": "entrar", "nome": self.nome(), "codigo": self.codigo})

    def voltar_a_partida(self):
        self.voltando = True
        self.ligar({"tipo": "voltar", "codigo": self.sessao["codigo"], "chave": self.sessao.get("chave", "")})

    def esquecer(self):
        if not self.esquecer_mesmo:
            self.esquecer_mesmo = True
            return
        self.largar()

    def largar(self):
        ajustes.gravar(SESSAO, {})
        self.sessao = None

    def desligar(self, despedida=True):
        if self.conexao:
            self.conexao.fechar(despedida=despedida)
        self.conexao, self.esperando, self.voltando = None, None, False

    def cancelar(self):
        """Fecha a sala que ainda esperava o amigo."""
        if self.esperando:
            self.largar()
        self.desligar()

    def sair(self):
        self.cancelar()
        self.app.ir("inicio")

    def copiar(self):
        try:
            pygame.scrap.put_text(self.esperando["codigo"])
            self.copiado = time.monotonic()
        except pygame.error:
            self.mensagem = "Não deu para copiar. Anote o código."

    def colar(self):
        try:
            colado = pygame.scrap.get_text()
        except pygame.error:
            colado = ""
        self.codigo = ""
        self.digitar(colado)

    def digitar(self, letras):
        limpo = protocolo.normalizar_codigo(self.codigo + letras)
        self.codigo, self.mensagem = limpo[: protocolo.TAMANHO_CODIGO], ""

    # ---------- rede ----------
    def atualizar(self, ms):
        while self.conexao and not self.conexao.eventos.empty():
            self.receber(self.conexao.eventos.get())

    def receber(self, m):
        tipo = m.get("tipo")
        if tipo == "sala":
            self.sessao = {"url": self.url, "codigo": str(m.get("codigo")), "chave": str(m.get("chave"))}
            anterior = ajustes.ler(SESSAO, {})
            if anterior.get("codigo") == self.sessao["codigo"]:
                self.sessao["registrada"] = anterior.get("registrada", 0)
            ajustes.gravar(SESSAO, self.sessao)
        elif tipo == "estado":
            try:
                PartidaOnline.de(m)
            except ValueError:
                self.desligar()
                self.mensagem = MENSAGENS["invalido"]
                return
            if m.get("comecou"):
                conexao, self.conexao = self.conexao, None
                self.app.mostrar(JogoOnline(self.app, conexao, m))
            else:
                self.esperando = m
                self.mensagem = ""
        elif tipo == "erro":
            motivo = m.get("motivo")
            if motivo == "servidor_cheio" and self.esperando:
                return  # recusa passageira na reconexão: a conexão continua tentando
            if motivo == "sala_vencida" and (self.voltando or self.esperando):
                self.largar()
            self.desligar(despedida=False)
            self.mensagem = MENSAGENS.get(motivo, MENSAGENS["invalido"])
        elif tipo == "caiu":
            self.mensagem = "Sem conexão. Tentando voltar..."

    # ---------- desenho ----------
    def casas(self, letras, x, y, lado, cursor=False):
        """O código escrito em casas de tabuleiro, três de cada vez."""
        tabuleiro = temas.TABULEIROS[self.ajustes.tabuleiro % len(temas.TABULEIROS)]
        for i in range(protocolo.TAMANHO_CODIGO):
            r = self.ret(x + i * lado + (lado // 4 if i >= 3 else 0), y, lado, lado)
            clara = i % 2 == 0
            pygame.draw.rect(self.sup, tabuleiro.clara if clara else tabuleiro.escura, r)
            tinta = (48, 30, 18) if clara else (255, 244, 226)
            if i < len(letras):
                texto.escrever(self.sup, letras[i], self.px(lado * 0.62), tinta, True, center=r.center)
            if cursor and i == len(letras):
                pygame.draw.rect(self.sup, ACENTO_CLARO, r, max(2, self.px(5)))

    def desenhar(self):
        self.link("Voltar", 60, 34, self.sair)
        self.escrever("Jogar online", 60, 66, 42, titulo=True)
        if not self.url:
            self.em_breve()
        elif self.esperando:
            self.sala_de_espera()
        elif self.conexao:
            self.conectando()
        else:
            self.formulario()

    def tabuleiro_ao_lado(self, invertido=False):
        v = self.visao
        v.invertido = invertido
        v.encaixar(self.ret(40, 140, 600, 600))
        v.fundo(self.sup)
        v.pecas(self.sup, chess.Board())

    def em_breve(self):
        self.tabuleiro_ao_lado()
        x = 700
        self.escrever("Em breve", x, 270, 56, titulo=True)
        fim = self.paragrafo("Jogar com um amigo por código chega numa próxima versão.", x, 356, 500, 24)
        self.paragrafo(
            "Por enquanto, dá para jogar a dois neste mesmo computador, em Nova partida.",
            x,
            fim + 16,
            500,
            18,
            self.cor.fraco,
        )
        self.principal("Voltar ao menu", x, 540, 330, lambda: self.app.ir("inicio"))

    def conectando(self):
        passou = time.monotonic() - self.desde
        pontos = "." * (int(passou * 3) % 4)
        self.escrever("Conectando" + pontos, 640, 320, 40, titulo=True, ancora="midtop")
        if passou > 4:
            self.escrever("O servidor pode estar acordando.", 640, 392, 21, ancora="midtop")
            self.escrever("Isso leva até um minuto.", 640, 424, 19, self.cor.fraco, ancora="midtop")
        self.link("Cancelar", 640, 500, self.cancelar, 21, ancora="midtop")

    def sala_de_espera(self):
        e = self.esperando
        lado = 112
        largura = lado * protocolo.TAMANHO_CODIGO + lado // 4
        self.escrever("Diga este código para quem vai jogar com você", 640, 180, 24, ancora="midtop")
        self.casas(str(e.get("codigo", "")), (1280 - largura) // 2, 236, lado)
        copiado = time.monotonic() - self.copiado < 2
        self.principal("Copiado" if copiado else "Copiar código", 475, 392, 330, self.copiar)
        resta = max(0, int(protocolo.ESPERA_AMIGO - (time.monotonic() - self.desde)))
        self.escrever(
            f"Esperando a outra pessoa. O código vale por mais {resta // 60}:{resta % 60:02d}.",
            640,
            480,
            18,
            self.cor.fraco,
            ancora="midtop",
        )
        relogio = temas.RELOGIOS[e["relogio"]][0]
        cor = "brancas" if e.get("voce") == "w" else "pretas"
        tipo = "Xadrez960" if e.get("chess960") else "Xadrez clássico"
        self.escrever(f"{tipo}, {relogio.lower()}. Você joga de {cor}.", 640, 510, 18, self.cor.fraco, ancora="midtop")
        self.escrever("A pessoa abre Jogar online e escolhe Entrar com código.", 640, 540, 18, ancora="midtop")
        if self.mensagem:
            self.escrever(self.mensagem, 640, 580, 19, ACENTO_CLARO, ancora="midtop")
        self.link("Cancelar a sala", 640, 620, self.cancelar, 19, ancora="midtop")

    def formulario(self):
        a = self.ajustes
        self.tabuleiro_ao_lado(self.aba == 0 and a.online_cor == 1)
        x, largura = 700, 520
        if self.sessao:
            self.escrever(f"Partida aberta na sala {self.sessao['codigo']}", x, 76, 18)
            self.link("Voltar a ela", x, 108, self.voltar_a_partida, 19, ativo=True)
            esquecer = "Confirmar?" if self.esquecer_mesmo else "Esquecer"
            self.link(esquecer, x + 160, 108, self.esquecer, 19, ativo=self.esquecer_mesmo)

        self.escrever("Seu nome", x, 160, 15, self.cor.fraco)
        r = self.ret(x, 180, 330, 38)
        ativo = self.campo == "nome"
        self.clicavel(r, lambda: setattr(self, "campo", "nome"))
        cor = ACENTO_CLARO if ativo else self.cor.linha
        pygame.draw.line(self.sup, cor, r.bottomleft, r.bottomright, max(1, self.px(3 if ativo else 1)))
        cursor = "|" if ativo and pygame.time.get_ticks() % 1000 < 500 else ""
        escrito = a.nome_online + cursor if a.nome_online or ativo else "Jogador"
        texto.escrever(
            self.sup,
            escrito,
            self.px(22),
            self.cor.texto if a.nome_online or ativo else self.cor.fraco,
            midleft=(r.x + self.px(2), r.centery),
        )

        self.opcoes(["Criar sala", "Entrar com código"], self.aba, x, 252, self.trocar_aba, tamanho=26)
        self.linha(x, 306, largura)
        if self.aba == 0:
            self.escrever("Relógio", x, 322, 18, forte=True)
            self.opcoes(
                [r[0] for r in temas.RELOGIOS],
                a.online_relogio,
                x,
                354,
                lambda i: setattr(a, "online_relogio", i),
                largura,
                18,
                22,
            )
            self.escrever("Sua cor", x, 420, 18, forte=True)
            self.opcoes(["Brancas", "Pretas", "Sorteio"], a.online_cor, x, 452, lambda i: setattr(a, "online_cor", i))
            self.escrever("Jogo", x, 506, 18, forte=True)
            self.opcoes(
                ["Clássico", "Xadrez960"], a.online_variante, x, 538, lambda i: setattr(a, "online_variante", i)
            )
            self.principal("Criar sala", x, 612, 330, self.criar)
        else:
            self.escrever("Código que você recebeu", x, 322, 18, forte=True)
            area = self.ret(x, 362, 6 * 72 + 18, 72)
            self.clicavel(area, lambda: setattr(self, "campo", "codigo"))
            self.casas(self.codigo, x, 362, 72, cursor=self.campo == "codigo")
            self.escrever("Digite, ou cole com Ctrl+V.", x, 454, 16, self.cor.fraco)
            self.link("Colar", x + 6 * 72 + 18, 454, self.colar, 18, ancora="topright")
            self.principal("Entrar", x, 612, 330, self.entrar)
        if self.mensagem:
            self.paragrafo(self.mensagem, x, 678 if self.aba == 0 else 500, largura, 17, ACENTO_CLARO)
        self.escrever(
            "Só esta tela usa a internet. O resto do jogo funciona sem ela.",
            640,
            764,
            15,
            self.cor.fraco,
            ancora="midtop",
        )

    def trocar_aba(self, aba):
        self.aba, self.mensagem, self.trocar_mesmo = aba, "", False
        self.campo = "codigo" if aba else None

    # ---------- entrada ----------
    def evento(self, e):
        if e.type == pygame.MOUSEBUTTONDOWN and e.button == 1:
            if not self.clique(e.pos):
                self.campo = None
            return
        parado = self.url and not self.conexao
        if e.type == pygame.TEXTINPUT and parado and self.campo == "nome":
            self.ajustes.nome_online = (self.ajustes.nome_online + e.text)[: protocolo.MAX_NOME]
        elif e.type == pygame.TEXTINPUT and parado and self.campo == "codigo":
            self.digitar(e.text)
        elif e.type == pygame.KEYDOWN:
            if e.key == pygame.K_ESCAPE:
                self.cancelar() if self.conexao else self.sair()
            elif not parado:
                return
            elif e.key == pygame.K_BACKSPACE and self.campo == "nome":
                self.ajustes.nome_online = self.ajustes.nome_online[:-1]
            elif e.key == pygame.K_BACKSPACE and self.campo == "codigo":
                self.codigo = self.codigo[:-1]
            elif e.key == pygame.K_v and e.mod & (pygame.KMOD_CTRL | pygame.KMOD_META) and self.aba == 1:
                self.colar()
            elif e.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                self.entrar() if self.aba else self.criar()
