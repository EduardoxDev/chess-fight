"""A partida online vista pelo jogo: uma cópia do que o servidor diz. Nada aqui decide resultado."""

import chess

from .. import temas
from ..partida import Partida
from . import protocolo


def conferir(estado):
    """Os campos que as telas leem direto. O que não estiver como o combinado é recusado inteiro."""
    pares = all(
        isinstance(estado[campo], list) and len(estado[campo]) == 2 and all(type(v) is bool for v in estado[campo])
        for campo in ("conectado", "saiu", "revanche")
    )
    certo = (
        pares
        and estado["voce"] in ("w", "b")
        and estado["empate"] in ("w", "b", None)
        and isinstance(estado["codigo"], str)
        and type(estado["partida"]) is int
        and (estado["volta_em"] is None or type(estado["volta_em"]) is int)
        and isinstance(estado["lances"], list)
    )
    if not certo:
        raise ValueError("estado inválido")


class PartidaOnline(Partida):
    def guardar(self):
        """Quem guarda é o servidor. Assim a partida salva neste computador não é sobrescrita."""

    def correr_relogio(self, ms):
        """Só para mostrar entre uma mensagem e outra: tempo zerado não encerra nada."""
        if self.relogio and self.notas and not self.fim():
            self.tempo[self.t.turn] = max(0, self.tempo[self.t.turn] - ms)

    @classmethod
    def de(cls, estado):
        """Monta a partida a partir da mensagem "estado". ValueError se ela não fizer sentido."""
        try:
            conferir(estado)
            relogio = estado["relogio"]
            if type(relogio) is not int or not 0 <= relogio < len(temas.RELOGIOS):
                raise ValueError("relógio")
            nomes = tuple(protocolo.limpar_nome(n) for n in estado["nomes"])
            fen, chess960 = str(estado["fen"]), estado["chess960"] is True
            p = cls(False, relogio=relogio, nomes=nomes, fen=fen, chess960=chess960)
            for uci in estado["lances"]:
                p.jogar(p.t.parse_uci(uci))
            brancas, pretas = estado["tempo"]
            p.tempo = {chess.WHITE: max(0, int(brancas)), chess.BLACK: max(0, int(pretas))}
            if estado["fim"]:
                titulo, detalhe, vencedor = estado["fim"]
                if vencedor not in (True, False, None):
                    raise ValueError("vencedor")
                p.encerrada = str(titulo)[:40], str(detalhe)[:60], vencedor
            return p
        except (KeyError, TypeError, AttributeError, IndexError) as e:
            raise ValueError("estado inválido") from e
