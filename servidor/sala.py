"""As salas e as partidas delas. O servidor é a autoridade; aqui não há rede nem espera.

`hora` é uma função que devolve segundos (time.monotonic no servidor, um relógio falso nos testes).
"""

import hmac
import math
import secrets

import chess

from chessfight import temas
from chessfight.online import protocolo
from chessfight.partida import Partida

from .limites import Janela

MAX_SALAS = 500
FIM_PARADO = 10 * 60  # sala com partida terminada, esperando revanche
PARTIDA_PARADA = 6 * 3600  # partida sem nenhum lance
LEMBRAR_VENCIDA = 3600  # para dizer "sala vencida" em vez de "código errado"


class Recusa(Exception):
    def __init__(self, motivo):
        super().__init__(motivo)
        self.motivo = motivo


class Jogador:
    def __init__(self, nome):
        self.nome = nome
        self.chave = secrets.token_urlsafe(24)
        self.conectado = True
        self.ausente_desde = None
        self.saiu = False


class Sala:
    def __init__(self, hora, codigo, nome, relogio, cor, variante):
        self.hora, self.codigo, self.relogio, self.variante = hora, codigo, relogio, variante
        self.jogadores = [Jogador(nome)]
        self.cor_do_dono = secrets.choice((chess.WHITE, chess.BLACK)) if cor == "sorteio" else cor == "w"
        self.numero = 1  # sobe a cada revanche
        self.criada = self.mexida = self.relogio_em = hora()
        self.nova_partida()

    # ---------- quem é quem ----------
    def cor_de(self, indice):
        return self.cor_do_dono if indice == 0 else not self.cor_do_dono

    def indice(self, cor):
        return 0 if cor == self.cor_do_dono else 1

    def chave(self, cor):
        return self.jogadores[self.indice(cor)].chave

    def completa(self):
        return len(self.jogadores) == 2

    def nome(self, cor):
        i = self.indice(cor)
        return self.jogadores[i].nome if i < len(self.jogadores) else ""

    def nova_partida(self):
        fen = chess.Board.from_chess960_pos(secrets.randbelow(960)).fen() if self.variante == "960" else None
        nomes = self.nome(chess.WHITE), self.nome(chess.BLACK)
        self.partida = Partida(False, relogio=self.relogio, nomes=nomes, fen=fen, chess960=self.variante == "960")
        self.oferta = None  # cor que propôs empate
        self.propos = {}  # cor -> meio-lance da última proposta
        self.quer_revanche = set()

    def sentar(self, nome):
        if nome == self.jogadores[0].nome:
            nome = f"{nome[: protocolo.MAX_NOME - 2]} 2"
        self.jogadores.append(Jogador(nome))
        self.partida.nomes = self.nome(chess.WHITE), self.nome(chess.BLACK)
        self.relogio_em = self.mexida = self.hora()

    # ---------- tempo ----------
    def atualizar(self):
        """Desconta o relógio e aplica o abandono. Devolve True se a partida acabou agora."""
        agora = self.hora()
        ms = int((agora - self.relogio_em) * 1000)
        self.relogio_em += ms / 1000
        if not self.completa() or self.partida.fim():
            return False
        self.partida.correr_relogio(ms)
        # o relógio só começa no primeiro lance: sem isto, quem não joga prenderia o outro para sempre
        if not self.partida.t.move_stack and agora - self.mexida > protocolo.PRIMEIRO_LANCE:
            self.partida.encerrada = "Partida cancelada", "Ninguém fez o primeiro lance", None
        if not self.partida.fim():
            foi = [j for j in self.jogadores if not j.conectado and agora - j.ausente_desde > protocolo.PRAZO_VOLTA]
            if len(foi) == 1 and self.jogadores[1 - self.jogadores.index(foi[0])].conectado:
                vencedor = not self.cor_de(self.jogadores.index(foi[0]))
                self.partida.encerrada = "Abandono", self.partida.vitoria(vencedor), vencedor
        if self.partida.fim():
            self.mexida = agora
            return True
        return False

    def venceu_o_prazo(self):
        agora = self.hora()
        sumidos = [j for j in self.jogadores if not j.conectado and agora - j.ausente_desde > protocolo.PRAZO_VOLTA]
        if len(sumidos) == len(self.jogadores) or all(j.saiu for j in self.jogadores):
            return True
        if not self.completa():
            return agora - self.criada > protocolo.ESPERA_AMIGO
        return agora - self.mexida > (FIM_PARADO if self.partida.fim() else PARTIDA_PARADA)

    # ---------- conexão ----------
    def desconectar(self, cor):
        j = self.jogadores[self.indice(cor)]
        if j.conectado:
            j.conectado, j.ausente_desde = False, self.hora()
        # quem saiu não pode ser levado para uma partida nova que não está vendo
        self.quer_revanche.discard(self.indice(cor))

    # ---------- ações ----------
    def _em_jogo(self):
        self.atualizar()
        if not self.completa() or self.partida.fim():
            raise Recusa("lance_recusado")

    def lance(self, cor, uci, n):
        self._em_jogo()
        t = self.partida.t
        if t.turn != cor or n != len(t.move_stack) or not isinstance(uci, str):
            raise Recusa("lance_recusado")
        try:
            jogada = t.parse_uci(uci)
        except ValueError:
            raise Recusa("lance_recusado") from None
        if not jogada:  # "0000" passa a vez e não é um lance do xadrez
            raise Recusa("lance_recusado")
        self.partida.jogar(jogada)
        self.relogio_em = self.mexida = self.hora()
        if self.oferta is not None and self.oferta != cor:
            self.oferta = None

    def desistir(self, cor):
        self._em_jogo()
        self.partida.desistir(cor)
        self.mexida = self.hora()

    def empate(self, cor):
        """Propõe; se o outro já tinha proposto, fecha o acordo."""
        self._em_jogo()
        if self.oferta == (not cor):
            self.partida.empatar()
            self.oferta, self.mexida = None, self.hora()
        elif self.oferta is None and self.propos.get(cor) != len(self.partida.t.move_stack):
            self.oferta = cor
            self.propos[cor] = len(self.partida.t.move_stack)

    def recusar(self, cor):
        if self.oferta == (not cor):
            self.oferta = None

    def revanche(self, cor, numero=None):
        if numero is not None and numero != self.numero:
            return  # segundo clique que chegou com a partida nova já aberta
        if not self.partida.fim() or any(j.saiu for j in self.jogadores):
            raise Recusa("invalido")
        self.quer_revanche.add(self.indice(cor))
        self.mexida = self.hora()
        if len(self.quer_revanche) == 2:
            self.cor_do_dono = not self.cor_do_dono
            self.numero += 1
            self.relogio_em = self.hora()
            self.nova_partida()

    # ---------- o que vai para o jogo ----------
    def estado(self, cor):
        p, agora = self.partida, self.hora()
        por_cor = [self.indice(c) for c in (chess.WHITE, chess.BLACK)]
        outro = self.indice(not cor)
        volta_em = None
        if self.completa() and not self.jogadores[outro].conectado:
            volta_em = max(0, math.ceil(protocolo.PRAZO_VOLTA - (agora - self.jogadores[outro].ausente_desde)))
        fim = p.fim()
        letra = {True: "w", False: "b", None: None}
        return {
            "tipo": "estado",
            "codigo": self.codigo,
            "voce": letra[cor],
            "nomes": [self.nome(chess.WHITE), self.nome(chess.BLACK)],
            "comecou": self.completa(),
            "partida": self.numero,
            "relogio": self.relogio,
            "chess960": p.t.chess960,
            "fen": p.t.root().fen(),
            "lances": [j.uci() for j in p.t.move_stack],
            "tempo": [p.tempo[chess.WHITE], p.tempo[chess.BLACK]],
            "fim": list(fim) if fim else None,
            "conectado": [i < len(self.jogadores) and self.jogadores[i].conectado for i in por_cor],
            "saiu": [i < len(self.jogadores) and self.jogadores[i].saiu for i in por_cor],
            "volta_em": volta_em,
            "empate": letra[self.oferta],
            "revanche": [i in self.quer_revanche for i in por_cor],
        }


class Salas:
    def __init__(self, hora):
        self.hora = hora
        self.abertas = {}
        self.vencidas = {}  # código -> quando venceu
        self.tentativas = Janela(protocolo.TENTATIVAS, protocolo.JANELA_LIMITE, hora)
        self.criadas = Janela(protocolo.SALAS_POR_ENDERECO, protocolo.JANELA_LIMITE, hora)

    def sortear_codigo(self):
        while True:
            codigo = "".join(secrets.choice(protocolo.ALFABETO) for _ in range(protocolo.TAMANHO_CODIGO))
            if codigo not in self.abertas and codigo not in self.vencidas:
                return codigo

    def criar(self, nome, relogio, cor, variante, endereco):
        valido = (
            type(relogio) is int
            and 0 <= relogio < len(temas.RELOGIOS)
            and cor in ("w", "b", "sorteio")
            and variante in ("classico", "960")
        )
        if not valido:
            raise Recusa("invalido")
        if self.criadas.estourou(endereco):
            raise Recusa("muitas_tentativas")
        if len(self.abertas) >= MAX_SALAS:
            raise Recusa("servidor_cheio")
        self.criadas.registrar(endereco)
        codigo = self.sortear_codigo()
        sala = Sala(self.hora, codigo, protocolo.limpar_nome(nome), relogio, cor, variante)
        self.abertas[codigo] = sala
        return sala, sala.cor_de(0)

    def _sala(self, codigo):
        codigo = protocolo.normalizar_codigo(codigo)
        sala = self.abertas.get(codigo)
        if sala and sala.venceu_o_prazo():
            self.fechar(sala)
            sala = None
        return codigo, sala

    def _barrar(self, endereco):
        if self.tentativas.estourou(endereco):
            raise Recusa("muitas_tentativas")

    def _recusar(self, motivo, endereco):
        self.tentativas.registrar(endereco)
        raise Recusa(motivo)

    def entrar(self, codigo, nome, endereco):
        self._barrar(endereco)
        codigo, sala = self._sala(codigo)
        if not sala:
            self._recusar("sala_vencida" if codigo in self.vencidas else "codigo_errado", endereco)
        if sala.completa():
            self._recusar("sala_cheia", endereco)
        sala.sentar(protocolo.limpar_nome(nome))
        return sala, sala.cor_de(1)

    def voltar(self, codigo, chave, endereco):
        """A chave certa passa mesmo com o endereço barrado: outra pessoa na mesma rede não derruba a partida."""
        _, sala = self._sala(codigo)
        if sala and isinstance(chave, str):
            for i, j in enumerate(sala.jogadores):
                if hmac.compare_digest(j.chave.encode(), chave.encode("utf-8", "replace")) and not j.saiu:
                    sala.atualizar()
                    j.conectado, j.ausente_desde = True, None
                    return sala, sala.cor_de(i)
        self._barrar(endereco)
        self._recusar("sala_vencida", endereco)

    def sair(self, sala, cor):
        """Saída de propósito: cancela a sala vazia ou avisa que não haverá revanche."""
        if sala.completa() and not sala.partida.fim():
            return  # sair no meio não é desistir: vale o prazo de volta
        sala.jogadores[sala.indice(cor)].saiu = True
        if not sala.completa() or all(j.saiu for j in sala.jogadores):
            self.fechar(sala)

    def fechar(self, sala):
        if self.abertas.pop(sala.codigo, None):
            self.vencidas[sala.codigo] = self.hora()

    def tique(self):
        """Chamado várias vezes por segundo. Devolve as salas que mudaram."""
        mudaram = []
        for sala in list(self.abertas.values()):
            if sala.atualizar():
                mudaram.append(sala)
            elif sala.venceu_o_prazo():
                self.fechar(sala)
        for codigo, quando in list(self.vencidas.items()):
            if self.hora() - quando > LEMBRAR_VENCIDA:
                del self.vencidas[codigo]
        self.tentativas.limpar()
        self.criadas.limpar()
        return mudaram
