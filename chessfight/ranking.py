"""Rank, rate e perfis das partidas que valem pontos. Tudo fica neste computador.

A ranqueada mexe nos pontos de `rank`; a normal mexe no `rate`, um número à parte que só serve
para escolher o adversário. A conta é a do sistema Elo. Os valores valem só dentro deste jogo.
"""

import random
from collections import namedtuple

import chess

from . import ajustes
from .partida import RANQUEADA, Partida

ARQUIVO = "ranking.json"
INICIAL, PISO = 800, 100
FOLGA = 60  # o computador sai até tantos pontos acima ou abaixo de você
MODOS = {"ranqueada": "rank", "normal": "rate"}  # modo -> número que ele mexe
RELOGIOS = [2, 3, 4, 5]  # índices de temas.RELOGIOS: 3+2, 5, 10 e 15+10

Rank = namedtuple("Rank", "nome peca minimo proximo")
_FAIXAS = [("Peão", "P", 0), ("Cavalo", "N", 900), ("Bispo", "B", 1100), ("Torre", "R", 1300),
           ("Dama", "Q", 1500), ("Rei", "K", 1700)]  # fmt: skip
RANKS = [Rank(*f, _FAIXAS[i + 1][2] if i + 1 < len(_FAIXAS) else None) for i, f in enumerate(_FAIXAS)]

# (pontos, profundidade, segundos, erro) do computador; entre duas linhas, erro e tempo variam aos poucos
_FORCAS = [(400, 1, 0.3, 380), (800, 1, 0.4, 220), (1000, 2, 0.6, 130), (1200, 2, 0.7, 90),
           (1400, 3, 1.2, 30), (1600, 4, 2.0, 10), (1800, 6, 3.5, 0)]  # fmt: skip


def rank(pontos):
    return next(r for r in reversed(RANKS) if pontos >= r.minimo)


def forca(pontos):
    """(profundidade, segundos, erro) para o computador jogar como alguém com esses pontos."""
    pontos = max(_FORCAS[0][0], min(_FORCAS[-1][0], pontos))
    for (a, prof, seg_a, erro_a), (b, _, seg_b, erro_b) in zip(_FORCAS, _FORCAS[1:], strict=False):
        if pontos < b:
            parte = (pontos - a) / (b - a)
            return prof, seg_a + (seg_b - seg_a) * parte, erro_a + (erro_b - erro_a) * parte
    return _FORCAS[-1][1:]


def novos_pontos(meus, dele, resultado, jogos):
    """`resultado`: 1 vitória, 0,5 empate, 0 derrota. `jogos`: quantos já jogou nesse modo."""
    passo = 40 if jogos < 10 else 24
    esperado = 1 / (1 + 10 ** ((dele - meus) / 400))
    return max(PISO, round(meus + passo * (resultado - esperado)))


# ---------- perfis ----------
def _perfis():
    d = ajustes.ler(ARQUIVO, {})
    perfis = d.get("perfis") if isinstance(d, dict) else None
    return perfis if isinstance(perfis, dict) else {}


def nomes():
    return sorted(_perfis())


def perfil(nome):
    """O perfil completo; o que faltar ou estiver estragado volta ao começo."""
    salvo = _perfis().get(nome)
    salvo = salvo if isinstance(salvo, dict) else {}
    saida = {}
    for numero in MODOS.values():
        saida[numero] = salvo[numero] if isinstance(salvo.get(numero), int) else INICIAL
    for modo in MODOS:
        placar = salvo.get(modo)
        certo = isinstance(placar, list) and len(placar) == 3 and all(isinstance(n, int) for n in placar)
        saida[modo] = placar if certo else [0, 0, 0]  # vitórias, derrotas, empates
    return saida


def gravar(nome, **mudancas):
    perfis = _perfis()
    perfis[nome] = {**perfil(nome), **mudancas}
    ajustes.gravar(ARQUIVO, {"perfis": perfis})


def sugeridos(nome, modo):
    """Os outros perfis, do mais parecido com `nome` para o mais distante."""
    numero = MODOS[modo]
    meus = perfil(nome)[numero]
    return sorted((n for n in nomes() if n != nome), key=lambda n: (abs(perfil(n)[numero] - meus), n))


# ---------- partidas ----------
def nova_partida(modo, nome, outro=None, relogio=4):
    """Partida valendo pontos, já salva: contra o computador ou, com `outro`, contra uma pessoa."""
    cor = random.choice(chess.COLORS)
    for n in filter(None, (nome, outro)):
        gravar(n)
    if outro:
        par = (nome, outro) if cor else (outro, nome)
        p = Partida(False, humano=cor, relogio=relogio, nomes=par, modo=modo)
    else:
        adversario = perfil(nome)[MODOS[modo]] + random.randint(-FOLGA, FOLGA)
        par = (nome, "") if cor else ("", nome)
        p = Partida(True, humano=cor, relogio=relogio, nomes=par, modo=modo, forca=max(PISO, adversario))
    p.guardar()
    return p


def registrar(p):
    """Aplica o resultado nos perfis. Devolve {nome: (pontos antes, pontos depois)}."""
    numero, vencedor = MODOS[p.modo], p.fim()[2]
    brancas, pretas = p.nomes
    jogadores = {chess.WHITE: brancas, chess.BLACK: pretas}
    if p.contra_computador:
        jogadores = {p.humano: jogadores[p.humano]}
    antes = {nome: perfil(nome) for nome in jogadores.values()}
    mudancas = {}
    for cor, nome in jogadores.items():
        meu = antes[nome]
        dele = p.forca if p.contra_computador else antes[jogadores[not cor]][numero]
        resultado = 0.5 if vencedor is None else 1 if vencedor == cor else 0
        depois = novos_pontos(meu[numero], dele, resultado, sum(meu[p.modo]))
        placar = list(meu[p.modo])
        placar[2 if vencedor is None else 0 if vencedor == cor else 1] += 1
        gravar(nome, **{numero: depois, p.modo: placar})
        mudancas[nome] = (meu[numero], depois)
    ajustes.gravar(RANQUEADA, {})
    return mudancas
