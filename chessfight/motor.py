"""O adversário: minimax com poda alfa-beta."""

import random
import time

import chess

VALOR = {chess.PAWN: 100, chess.KNIGHT: 320, chess.BISHOP: 330, chess.ROOK: 500, chess.QUEEN: 900, chess.KING: 0}
MATE = 100_000


class TempoEsgotado(Exception):
    pass


def _posicao(tipo, casa, cor, final):
    """Bônus pela casa onde a peça está."""
    if cor == chess.BLACK:
        casa = chess.square_mirror(casa)
    col, lin = chess.square_file(casa), chess.square_rank(casa)
    centro = 6 - int(abs(col - 3.5) + abs(lin - 3.5))
    if tipo == chess.PAWN:
        return lin * lin * 2 + (12 if col in (3, 4) and lin in (2, 3, 4) else 0)
    if tipo == chess.KNIGHT:
        return centro * 9 - 25
    if tipo == chess.BISHOP:
        return centro * 5 - 10 - (15 if lin == 0 else 0)
    if tipo == chess.ROOK:
        return 20 if lin == 6 else 0
    if tipo == chess.QUEEN:
        return centro * 2
    if final:
        return centro * 10
    return (30 if col in (1, 2, 6) else 0) - lin * 20


def _avaliar(t):
    pecas = t.piece_map()
    final = sum(VALOR[p.piece_type] for p in pecas.values() if p.piece_type != chess.PAWN) <= 2600
    nota = 0
    for casa, p in pecas.items():
        v = VALOR[p.piece_type] + _posicao(p.piece_type, casa, p.color, final)
        nota += v if p.color == t.turn else -v
    return nota


def _ordenar(t, jogadas):
    def peso(j):
        if t.is_capture(j):
            vitima = t.piece_type_at(j.to_square) or chess.PAWN
            return 10_000 + VALOR[vitima] * 10 - VALOR[t.piece_type_at(j.from_square)]
        return VALOR[j.promotion] if j.promotion else 0

    return sorted(jogadas, key=peso, reverse=True)


def _capturas(t, alfa, beta, acabou):
    """Segue só as capturas, para não parar no meio de uma troca."""
    if acabou():
        raise TempoEsgotado
    nota = _avaliar(t)
    if nota >= beta:
        return beta
    alfa = max(alfa, nota)
    for j in _ordenar(t, t.generate_legal_captures()):
        t.push(j)
        nota = -_capturas(t, -beta, -alfa, acabou)
        t.pop()
        if nota >= beta:
            return beta
        alfa = max(alfa, nota)
    return alfa


def _busca(t, nivel, alfa, beta, altura, acabou):
    if t.is_repetition(2) or t.halfmove_clock >= 100 or t.is_insufficient_material():
        return 0
    jogadas = list(t.legal_moves)
    if not jogadas:
        return -MATE + altura if t.is_check() else 0
    if nivel <= 0:
        return _capturas(t, alfa, beta, acabou)
    for j in _ordenar(t, jogadas):
        t.push(j)
        nota = -_busca(t, nivel - 1, -beta, -alfa, altura + 1, acabou)
        t.pop()
        if nota >= beta:
            return beta
        alfa = max(alfa, nota)
    return alfa


def _relogio(segundos, parar=None):
    """Função que diz se a busca deve parar: acabou o tempo ou ninguém quer mais a resposta."""
    limite = time.monotonic() + segundos
    return lambda: time.monotonic() > limite or (parar is not None and parar.is_set())


def escolher(tabuleiro, profundidade=4, segundos=1.5, erro=0, parar=None):
    """Aprofunda até o limite; `erro` sorteia um engano para os níveis fáceis."""
    acabou = _relogio(segundos, parar)
    jogadas = list(tabuleiro.legal_moves)
    random.shuffle(jogadas)
    jogadas = _ordenar(tabuleiro, jogadas)
    melhor = jogadas[0]
    for nivel in range(1, profundidade + 1):
        t = tabuleiro.copy()  # o estouro do tempo deixa a cópia no meio de uma linha
        alfa, escolha, preferida = -MATE - 1, None, -10 * MATE
        try:
            for j in jogadas:
                t.push(j)
                # com erro, cada jogada precisa da nota exata, sem poda na raiz
                teto = MATE + 1 if erro else -alfa
                nota = -_busca(t, nivel - 1, -MATE - 1, teto, 1, acabou)
                t.pop()
                sorteada = nota + random.gauss(0, erro) if erro else nota
                if sorteada > preferida:
                    preferida, escolha = sorteada, j
                alfa = max(alfa, nota)
        except TempoEsgotado:
            break
        melhor = escolha
        jogadas.remove(melhor)
        jogadas.insert(0, melhor)
        if alfa > MATE - 100:
            break
    return melhor


def avaliar(tabuleiro):
    """Vantagem das brancas em centipeões, depois de resolvidas as capturas."""
    try:
        nota = _capturas(tabuleiro.copy(), -MATE, MATE, _relogio(0.3))
    except TempoEsgotado:
        nota = _avaliar(tabuleiro)
    return nota if tabuleiro.turn else -nota
