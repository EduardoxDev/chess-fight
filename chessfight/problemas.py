"""Verificação de mates forçados, usada pelos desafios e pelo gerador deles."""


def forca_mate(t, lances):
    """O lado da vez dá mate em até `lances` jogadas, seja qual for a resposta?"""
    return any(jogada_resolve(t, j, lances) for j in t.legal_moves)


def jogada_resolve(t, jogada, lances):
    if lances == 1 and not t.gives_check(jogada):
        return False
    t.push(jogada)
    try:
        if t.is_checkmate():
            return True
        if lances == 1 or not any(t.legal_moves):
            return False
        for resposta in list(t.legal_moves):
            t.push(resposta)
            ok = forca_mate(t, lances - 1)
            t.pop()
            if not ok:
                return False
        return True
    finally:
        t.pop()


def solucoes(t, lances):
    return [j for j in t.legal_moves if jogada_resolve(t, j, lances)]


def melhor_defesa(t, lances):
    """A resposta que mais demora a levar mate."""
    respostas = list(t.legal_moves)
    for resposta in respostas:
        t.push(resposta)
        rapido = lances > 1 and forca_mate(t, lances - 1)
        t.pop()
        if not rapido:
            return resposta
    return respostas[0]
