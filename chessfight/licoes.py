"""A trilha "Aprender": posição de cada passo, respostas aceitas e progresso. Não desenha nada.

O conteúdo fica em `recursos/licoes/*.json`, um arquivo por nível. Cada passo tem `texto` e, quando pede
um lance, `criterio`. O teste `tests/test_licoes.py` valida todas as posições e soluções.
"""

import json
from functools import lru_cache

import chess

from . import ajustes
from .arte import RECURSOS
from .problemas import solucoes

PROGRESSO = "aprender.json"
VALOR = {chess.PAWN: 1, chess.KNIGHT: 3, chess.BISHOP: 3, chess.ROOK: 5, chess.QUEEN: 9, chess.KING: 100}


class Passo:
    """Um passo pronto para jogar: tabuleiro, lances aceitos e resposta do adversário."""

    def __init__(self, dados, t, aceitos, resposta):
        self.dados, self.t, self.aceitos, self.resposta = dados, t, aceitos, resposta

    @property
    def de_leitura(self):
        return not self.aceitos

    def texto(self, chave, padrao=""):
        return self.dados.get(chave, padrao)


@lru_cache(maxsize=1)
def niveis():
    pasta = RECURSOS / "licoes"
    return [json.loads(f.read_text(encoding="utf-8")) for f in sorted(pasta.glob("*.json"))]


def todas():
    """(índice do nível, lição) de todas as lições, na ordem da trilha."""
    return [(n, licao) for n, nivel in enumerate(niveis()) for licao in nivel["licoes"]]


def achar(ident):
    return next((n, licao) for n, licao in todas() if licao["id"] == ident)


def _lances_da_partida(nivel, nome):
    t, lances = chess.Board(), []
    for san in niveis()[nivel]["partidas"][nome]["lances"].split():
        lances.append(t.push_san(san))
    return lances


def derivar(t, criterio):
    """Os lances que cumprem um critério simples (os demais são declarados na lição)."""
    tipo, _, alvo = criterio.partition(":")
    legais = list(t.legal_moves)
    if tipo == "vai":
        return [j for j in legais if j.to_square == chess.parse_square(alvo) and j.promotion in (None, chess.QUEEN)]
    if tipo == "peca":
        return [j for j in legais if j.from_square == chess.parse_square(alvo)]
    if tipo == "da_xeque":
        return [j for j in legais if t.gives_check(j)]
    if tipo == "sai_do_xeque":
        return legais if t.is_check() else []
    if tipo == "especial":
        eh = {
            "roque": t.is_kingside_castling,
            "roque_longo": t.is_queenside_castling,
            "en_passant": t.is_en_passant,
        }[alvo]
        return [j for j in legais if eh(j)]
    if tipo == "mate" and alvo == "1":
        return solucoes(t, 1)
    if tipo in ("seguro", "impede_mate", "cobre"):
        return [j for j in legais if _cumpre(t, j, tipo, alvo)]
    return []


def _cumpre(t, j, tipo, alvo):
    """Critérios que dependem de como fica o tabuleiro depois do lance."""
    if tipo == "seguro" and j.from_square != chess.parse_square(alvo):
        return False
    quem = t.turn
    t.push(j)
    try:
        if tipo == "seguro":
            return not t.is_attacked_by(not quem, j.to_square)
        if tipo == "cobre":
            return t.is_attacked_by(quem, chess.parse_square(alvo))
        return not (any(t.legal_moves) and solucoes(t, 1))
    finally:
        t.pop()


def montar(nivel, licao):
    """Todos os passos da lição, já com tabuleiro e lances."""
    passos, anterior = [], None
    for dados in licao["passos"]:
        resposta = None
        if "partida" in dados:
            lances = _lances_da_partida(nivel, dados["partida"])
            t, lance = chess.Board(), dados["lance"]
            for j in lances[:lance]:
                t.push(j)
            aceitos = [lances[lance]]
            if lance + 1 < len(lances):
                resposta = lances[lance + 1]
        else:
            if "fen" in dados:
                t = chess.Board(dados["fen"])
            elif "de" in dados:
                t = chess.Board()
                for san in dados["de"].split():
                    t.push_san(san)
            else:  # continua de onde o passo anterior parou
                t = anterior.t.copy()
                if anterior.aceitos:  # depois de um passo só de leitura a posição é a mesma
                    t.push(anterior.aceitos[0])
                    if anterior.resposta:
                        t.push(anterior.resposta)
            if "lances" in dados:
                aceitos = [chess.Move.from_uci(u) for u in dados["lances"]]
            elif "criterio" in dados:
                aceitos = derivar(t, dados["criterio"])
            else:
                aceitos = []
            if "resposta" in dados:
                resposta = chess.Move.from_uci(dados["resposta"])
        anterior = Passo(dados, t, aceitos, resposta)
        passos.append(anterior)
    return passos


def porque_nao(passo, t, jogada):
    """Explica, em linguagem de quem está começando, por que o lance não serve."""
    escrito = passo.dados.get("erros", {}).get(jogada.uci())
    if escrito:
        return escrito
    criterio = passo.texto("criterio")
    capturado = t.piece_type_at(jogada.to_square)
    movida = t.piece_type_at(jogada.from_square)
    quem = t.turn
    depois = t.copy(stack=False)
    depois.push(jogada)
    if depois.is_stalemate():
        return "Isso afoga o rei: ele não está em xeque e não tem lance. Daria empate."
    if any(depois.legal_moves) and solucoes(depois, 1):
        return "Cuidado: depois desse lance o adversário dá xeque-mate."
    if criterio.startswith("vai:"):
        return "Esse lance vale, mas não leva à casa que o exercício pede."
    if criterio.startswith("mate:"):
        if depois.is_check():
            return "É xeque, mas o rei ainda tem saída."
        return "Esse lance não força o mate."
    atacantes = depois.attackers(not quem, jogada.to_square)
    if atacantes:
        menor = min(VALOR[depois.piece_type_at(c)] for c in atacantes)
        defendida = depois.is_attacked_by(quem, jogada.to_square)
        perde = VALOR[movida] - (VALOR[capturado] if capturado else 0)
        if perde > 0 and (not defendida or menor < VALOR[movida]):
            return "Aí a sua peça pode ser capturada, e você sairia perdendo."
    return "Lance permitido pelas regras, mas não é o que este passo pede."


# ---------- progresso ----------
def progresso():
    d = ajustes.ler(PROGRESSO, {})
    if not isinstance(d, dict):
        d = {}
    feitas = d.get("concluidas")
    passos = d.get("passos")
    return {
        "concluidas": [i for i in feitas if isinstance(i, str)] if isinstance(feitas, list) else [],
        "passos": passos if isinstance(passos, dict) else {},
        "ultima": d.get("ultima") if isinstance(d.get("ultima"), str) else "",
    }


def anotar(ident, passo=0, concluida=False):
    """Guarda onde a pessoa parou; `concluida` marca a lição inteira."""
    d = progresso()
    d["ultima"] = ident
    if concluida:
        d["passos"].pop(ident, None)
        if ident not in d["concluidas"]:
            d["concluidas"].append(ident)
    else:
        d["passos"][ident] = passo
    ajustes.gravar(PROGRESSO, d)


def proxima():
    """A lição para o botão "Continuar": a última aberta se não acabou, senão a primeira por fazer."""
    d = progresso()
    ids = [licao["id"] for _, licao in todas()]
    if d["ultima"] in ids and d["ultima"] not in d["concluidas"]:
        return d["ultima"]
    depois = ids[ids.index(d["ultima"]) + 1 :] if d["ultima"] in ids else []
    return next((i for i in depois + ids if i not in d["concluidas"]), ids[0])
