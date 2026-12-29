"""Uma partida: jogadas, relógio, resultado e arquivo. Não desenha nada."""

import datetime
from pathlib import Path

import chess
import chess.pgn

from . import ajustes, temas

LETRAS = {"K": "R", "Q": "D", "R": "T", "B": "B", "N": "C"}  # notação em português
VALOR = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 0}
ARQUIVO = "partida.json"
RANQUEADA = "ranqueada.json"  # a partida valendo pontos é salva à parte, para uma livre não apagar
HISTORICO = "historico.json"


def destino(antes, jogada):
    """Casa onde a peça que se moveu vai parar. No Xadrez960 o roque é escrito como "rei pega a torre"."""
    if antes.is_castling(jogada):
        coluna = 6 if antes.is_kingside_castling(jogada) else 2
        return chess.square(coluna, chess.square_rank(jogada.from_square))
    return jogada.to_square


def destino_do_ultimo(t):
    antes = t.copy(stack=1)
    return destino(antes, antes.pop())


def em_perigo(t):
    """Peças de quem vai jogar que o adversário ganha: sem defesa, ou atacadas por peça que vale menos."""
    cor, casas = t.turn, []
    for casa, p in t.piece_map().items():
        if p.color != cor or p.piece_type == chess.KING:
            continue
        atacantes = [c for c in t.attackers(not cor, casa) if not t.is_pinned(not cor, c) or casa in t.pin(not cor, c)]
        if not atacantes:
            continue
        menor = min(VALOR[t.piece_type_at(c)] or 100 for c in atacantes)
        if not t.is_attacked_by(cor, casa) or menor < VALOR[p.piece_type]:
            casas.append(casa)
    return casas


class Partida:
    def __init__(
        self,
        contra_computador=True,
        nivel=2,
        humano=chess.WHITE,
        relogio=0,
        nomes=("", ""),
        fen=None,
        chess960=False,
        modo="",
        forca=0,
    ):
        self.contra_computador, self.nivel, self.humano = contra_computador, nivel, humano
        self.modo = modo  # "" partida livre, "ranqueada" ou "normal"
        self.forca = forca  # pontos do computador numa partida que vale
        self.relogio = relogio
        _, segundos, self.acrescimo = temas.RELOGIOS[relogio]
        self.tempo = {chess.WHITE: segundos * 1000, chess.BLACK: segundos * 1000}
        self.nomes = nomes  # (brancas, pretas)
        self.t = chess.Board(fen or chess.STARTING_FEN, chess960=chess960)
        self.notas = []
        self.encerrada = None  # (título, detalhe, vencedor) quando não vem do tabuleiro
        self.contada = False

    # ---------- consultas ----------
    def nome(self, cor):
        digitado = self.nomes[0 if cor else 1].strip()
        if self.contra_computador:
            if cor == self.humano:
                return digitado or "Você"
            if self.modo:
                return f"Computador ({self.forca})"
            return f"Computador ({temas.NIVEIS[self.nivel][0].lower()})"
        return digitado or ("Brancas" if cor else "Pretas")

    def vitoria(self, cor):
        if not self.contra_computador and not self.nomes[0 if cor else 1].strip():
            return f"As {'brancas' if cor else 'pretas'} venceram"
        return f"{self.nome(cor)} venceu"

    def vez_do_computador(self):
        return self.contra_computador and self.t.turn != self.humano and not self.fim()

    def fim(self):
        """(título, detalhe, vencedor) ou None."""
        if self.encerrada:
            return self.encerrada
        r = self.t.outcome()
        if r is None:
            # só o que já aconteceu no tabuleiro: um empate que dependeria do próximo lance não encerra a partida
            if self.t.is_fifty_moves():
                return "Empate", "50 lances sem captura nem lance de peão", None
            if self.t.is_repetition(3):
                return "Empate", "A mesma posição apareceu três vezes", None
            return None
        if r.winner is not None:
            return "Xeque-mate", self.vitoria(r.winner), r.winner
        motivo = {
            chess.Termination.STALEMATE: "Rei afogado",
            chess.Termination.INSUFFICIENT_MATERIAL: "Sem peças para dar mate",
            chess.Termination.SEVENTYFIVE_MOVES: "75 lances sem captura nem lance de peão",
            chess.Termination.FIVEFOLD_REPETITION: "A mesma posição apareceu cinco vezes",
        }
        return "Empate", motivo[r.termination], None

    def posicao(self, lance):
        """Tabuleiro depois de `lance` meios-lances."""
        t = self.t.copy()
        while len(t.move_stack) > lance:
            t.pop()
        return t

    def capturadas(self, cor, lance):
        """Peças que o jogador dessa cor tirou do adversário até `lance`."""
        tiradas, t = [], self.posicao(lance)
        while t.move_stack:
            j = t.pop()
            if t.turn == cor and t.is_capture(j):
                tiradas.append(chess.Piece(t.piece_type_at(j.to_square) or chess.PAWN, not cor))
        return sorted(tiradas, key=lambda p: -VALOR[p.piece_type])

    # ---------- ações ----------
    def jogar(self, jogada):
        san = self.t.san(jogada)
        if not san.startswith("O"):
            san = "".join(LETRAS.get(c, c) for c in san)
        quem = self.t.turn
        self.t.push(jogada)
        self.notas.append(san)
        if self.relogio and len(self.notas) > 1:
            self.tempo[quem] += self.acrescimo * 1000

    def desfazer(self):
        if not self.t.move_stack or self.fim():
            return
        quantas = 2 if self.contra_computador and self.t.turn == self.humano else 1
        for _ in range(min(quantas, len(self.t.move_stack))):
            self.t.pop()
            self.notas.pop()

    def correr_relogio(self, ms):
        if not self.relogio or not self.notas or self.fim():
            return
        cor = self.t.turn
        self.tempo[cor] = max(0, self.tempo[cor] - ms)
        if not self.tempo[cor]:
            if self.t.has_insufficient_material(not cor):
                self.encerrada = "Empate", "O tempo acabou, mas não há como dar mate", None
            else:
                self.encerrada = "Tempo esgotado", self.vitoria(not cor), not cor

    def desistir(self, cor=None):
        perdedor = cor if cor is not None else self.humano if self.contra_computador else self.t.turn
        self.encerrada = "Desistência", self.vitoria(not perdedor), not perdedor

    def empatar(self):
        self.encerrada = "Empate", "Combinado entre os jogadores", None

    # ---------- arquivos ----------
    def guardar(self):
        arquivo = RANQUEADA if self.modo else ARQUIVO
        # valendo pontos, salva desde o começo: sair antes do primeiro lance não troca o adversário
        if not (self.notas or self.modo) or self.fim():
            return ajustes.gravar(arquivo, {})
        ajustes.gravar(
            arquivo,
            {
                "contra_computador": self.contra_computador,
                "nivel": self.nivel,
                "humano": self.humano,
                "relogio": self.relogio,
                "nomes": list(self.nomes),
                "tempo": [self.tempo[True], self.tempo[False]],
                "jogadas": [j.uci() for j in self.t.move_stack],
                "fen": self.t.root().fen(),
                "chess960": self.t.chess960,
                "modo": self.modo,
                "forca": self.forca,
            },
        )

    @classmethod
    def salva(cls, arquivo=ARQUIVO):
        d = ajustes.ler(arquivo, {})
        try:
            p = cls(
                d["contra_computador"],
                d["nivel"],
                d["humano"],
                d["relogio"],
                tuple(d["nomes"]),
                d.get("fen"),
                d.get("chess960", False),
                d.get("modo", ""),
                d.get("forca", 0),
            )
            for uci in d["jogadas"]:
                p.jogar(p.t.parse_uci(uci))
            p.tempo = {True: d["tempo"][0], False: d["tempo"][1]}
            return p
        except (KeyError, ValueError, IndexError, TypeError):
            return None

    def registrar(self):
        """Acrescenta a partida terminada ao histórico (as 60 mais recentes)."""
        _, detalhe, vencedor = self.fim()
        entrada = {
            "data": datetime.date.today().strftime("%d/%m/%Y"),
            "brancas": self.nome(chess.WHITE),
            "pretas": self.nome(chess.BLACK),
            "vencedor": vencedor,
            "detalhe": detalhe,
            "fen": self.t.root().fen(),
            "chess960": self.t.chess960,
            "jogadas": [j.uci() for j in self.t.move_stack],
        }
        ajustes.gravar(HISTORICO, ([entrada] + ajustes.ler(HISTORICO, []))[:60])

    def exportar_pgn(self, pasta=None):
        pasta = Path(pasta or Path.home() / "Documents" / "ChessFight")
        pasta.mkdir(parents=True, exist_ok=True)
        jogo = chess.pgn.Game.from_board(self.t)
        agora = datetime.datetime.now()
        fim = self.fim()
        jogo.headers.update(
            {
                "Event": "Chess Fight",
                "Date": agora.strftime("%Y.%m.%d"),
                "White": self.nome(chess.WHITE),
                "Black": self.nome(chess.BLACK),
                "Result": "*" if not fim else {True: "1-0", False: "0-1", None: "1/2-1/2"}[fim[2]],
            }
        )
        destino = pasta / f"partida-{agora:%Y-%m-%d-%H%M%S}.pgn"
        destino.write_text(str(jogo) + "\n", encoding="utf-8")
        return destino
