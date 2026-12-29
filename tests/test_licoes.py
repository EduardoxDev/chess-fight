"""Valida o conteúdo inteiro da área Aprender: posição legal, solução legal e única quando a lição diz que é."""

import json
from pathlib import Path

import chess
import pytest

from chessfight import licoes, motor
from chessfight.problemas import forca_mate, solucoes

FINAIS = json.loads((Path(__file__).parent / "dados" / "finais.json").read_text(encoding="utf-8"))
TODAS = licoes.todas()
# critérios que provam que a resposta é a única; com os outros a lição não pode dizer que é
PROVAM_UNICA = ("vai", "peca", "mate", "melhor", "especial", "da_xeque", "tabela_exata", "tabela")
MARGEM = 150  # centipeões entre o melhor lance e o segundo, num golpe tático


def notas(t, profundidade):
    """Nota exata de cada lance, pela busca do próprio jogo."""
    saida = {}
    for j in t.legal_moves:
        t.push(j)
        saida[j] = -motor._busca(t, profundidade - 1, -motor.MATE - 1, motor.MATE + 1, 1, lambda: False)
        t.pop()
    return saida


def xeque_que_forca_mate(t, lances):
    """Mate forçado em que o atacante só dá xeques (basta para provar que o mate existe)."""
    if not t.gives_check(lances[0]):
        return False
    t.push(lances[0])
    try:
        if t.is_checkmate():
            return True
        if len(lances) == 1 and not any(t.legal_moves):
            return False
        for resposta in list(t.legal_moves):
            t.push(resposta)
            ok = _mata_com_xeques(t, 3)
            t.pop()
            if not ok:
                return False
        return True
    finally:
        t.pop()


def _mata_com_xeques(t, restam):
    for j in list(t.legal_moves):
        if not t.gives_check(j):
            continue
        t.push(j)
        try:
            if t.is_checkmate():
                return True
            if restam > 1:
                defesas = list(t.legal_moves)
                if all(_depois(t, r, restam - 1) for r in defesas):
                    return True
        finally:
            t.pop()
    return False


def _depois(t, resposta, restam):
    t.push(resposta)
    try:
        return _mata_com_xeques(t, restam)
    finally:
        t.pop()


def test_trilha_tem_os_cinco_niveis_e_nenhum_id_repetido():
    assert [n["nivel"] for n in licoes.niveis()] == [
        "Primeiros passos",
        "Iniciante",
        "Intermediário",
        "Avançado",
        "Mestre e grande mestre",
    ]
    ids = [licao["id"] for _, licao in TODAS]
    assert len(ids) == len(set(ids)) and all(licao["passos"] for _, licao in TODAS)


def test_a_licao_de_cada_peca_e_regra_existe():
    ids = {licao["id"] for _, licao in TODAS}
    pedidas = "tabuleiro torre bispo dama rei cavalo peao captura xeque mate roque en-passant promocao empates"
    assert set(pedidas.split()) <= ids


@pytest.mark.parametrize("nivel, licao", TODAS, ids=[licao["id"] for _, licao in TODAS])
def test_licao(nivel, licao):
    for i, passo in enumerate(licoes.montar(nivel, licao), 1):
        onde = f"{licao['id']} passo {i}"
        t, d = passo.t, passo.dados
        assert t.is_valid(), f"{onde}: posição ilegal {t.fen()} {t.status()!r}"
        assert d.get("texto"), onde
        for casa in d.get("casas", []):
            chess.parse_square(casa)
        for seta in d.get("setas", []):
            chess.parse_square(seta[:2]), chess.parse_square(seta[2:])
        criterio = d.get("criterio", "")
        if passo.de_leitura:
            assert not criterio and "partida" not in d, f"{onde}: pede lance e não aceita nenhum"
            continue
        assert d.get("dica") and d.get("certo"), f"{onde}: falta dica ou resposta"
        for j in passo.aceitos:
            assert j in t.legal_moves, f"{onde}: {j} não é legal em {t.fen()}"
            if passo.resposta:
                t.push(j)
                assert passo.resposta in t.legal_moves, f"{onde}: resposta {passo.resposta} ilegal depois de {j}"
                t.pop()
        for errado in d.get("erros", {}):
            assert chess.Move.from_uci(errado) in t.legal_moves and chess.Move.from_uci(errado) not in passo.aceitos
        if "partida" in d:
            continue  # o lance é o que foi jogado; `montar` já falha se a partida tiver lance ilegal
        tipo, _, alvo = criterio.partition(":")
        aceitos = set(passo.aceitos)
        if d.get("unica"):
            assert len(aceitos) == 1 and tipo in PROVAM_UNICA, f"{onde}: diz que é única e não prova ({aceitos})"
        if tipo in ("vai", "peca", "da_xeque", "sai_do_xeque", "especial", "seguro", "impede_mate", "cobre"):
            assert aceitos == set(licoes.derivar(t, criterio)), f"{onde}: {aceitos}"
        if tipo == "sai_do_xeque":
            assert t.is_check(), onde
        if tipo == "impede_mate":  # tem de existir a ameaça
            passada = t.copy(stack=False)
            passada.push(chess.Move.null())
            assert solucoes(passada, 1), f"{onde}: não havia mate ameaçado"
        if tipo == "cobre":
            assert not t.is_attacked_by(t.turn, chess.parse_square(alvo)), f"{onde}: a casa já estava coberta"
        if tipo == "mate":
            n = int(alvo)
            assert aceitos == set(solucoes(t, n)), f"{onde}: mates em {n} são {solucoes(t, n)}"
            assert n == 1 or not forca_mate(t, n - 1), f"{onde}: há mate mais curto"
        if tipo == "xeque_forcado":
            assert all(xeque_que_forca_mate(t, [j]) for j in aceitos), onde
        if tipo == "escolha":
            assert all(j.promotion for j in aceitos), onde
        if tipo in ("melhor", "ideia"):
            n = notas(t, d.get("profundidade", 3))
            ordem = sorted(n.items(), key=lambda par: -par[1])
            if tipo == "melhor":
                assert len(aceitos) == 1 and ordem[0][0] in aceitos, f"{onde}: o melhor é {ordem[:3]}"
                assert ordem[0][1] - ordem[1][1] >= MARGEM, f"{onde}: sem folga {ordem[:3]}"
            else:  # lance de ensino: não pode ser um erro grave
                for j in aceitos:
                    assert n[j] >= ordem[0][1] - MARGEM, f"{onde}: {j} perde material ({n[j]} contra {ordem[0]})"
        if tipo == "abertura":
            assert "de" in d and len(aceitos) == 1, onde
        if tipo == "tabela_depois":  # qualquer captura do adversário ainda deixa as brancas ganhando
            assert not d.get("unica"), onde
            for j in aceitos:
                t.push(j)
                capturas = list(t.generate_legal_captures())
                assert capturas, onde
                for captura in capturas:
                    t.push(captura)
                    assert FINAIS[t.fen()]["categoria"] == "win", f"{onde}: depois de {captura} não ganha"
                    t.pop()
                t.pop()
        elif tipo.startswith("tabela"):
            final = FINAIS[t.fen()]
            mantem = {"win": "loss", "draw": "draw"}[final["categoria"]]
            bons = {chess.Move.from_uci(u) for u, c in final["lances"].items() if c == mantem}
            assert aceitos <= bons, f"{onde}: {aceitos - bons} estraga o resultado; mantêm: {bons}"
            if tipo == "tabela_exata" or d.get("unica"):
                assert aceitos == bons, f"{onde}: outros lances também mantêm: {bons}"


def test_toda_licao_com_lance_explica_o_erro(mesa):
    for nivel, licao in TODAS:
        for passo in licoes.montar(nivel, licao):
            errados = [j for j in passo.t.legal_moves if j not in passo.aceitos]
            if passo.aceitos and errados:
                assert licoes.porque_nao(passo, passo.t, errados[0])


def test_progresso_salvo_e_arquivo_estragado():
    from chessfight import ajustes

    assert licoes.proxima() == TODAS[0][1]["id"]
    licoes.anotar("torre", 1)
    assert licoes.proxima() == "torre" and licoes.progresso()["passos"]["torre"] == 1
    licoes.anotar("torre", concluida=True)
    assert "torre" in licoes.progresso()["concluidas"] and licoes.proxima() == "bispo"
    ajustes.gravar(licoes.PROGRESSO, [1, 2])
    assert licoes.progresso()["concluidas"] == []
