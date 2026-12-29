"""Regras do servidor, sem rede: salas, relógio, volta, abandono e limites."""

import chess
import pytest

from chessfight.online import protocolo
from servidor.sala import Recusa, Salas


class Hora:
    def __init__(self):
        self.t = 1000.0

    def __call__(self):
        return self.t


@pytest.fixture
def hora():
    return Hora()


@pytest.fixture
def salas(hora):
    return Salas(hora)


def mesa(salas, relogio=0, cor="w", variante="classico"):
    """Sala com os dois já sentados. Devolve (sala, cor do dono, cor do amigo)."""
    sala, dono = salas.criar("Ana", relogio, cor, variante, "1.1.1.1")
    _, amigo = salas.entrar(sala.codigo, "Bia", "2.2.2.2")
    return sala, dono, amigo


def lances(sala, *ucis):
    for uci in ucis:
        sala.lance(sala.partida.t.turn, uci, len(sala.partida.t.move_stack))


def recusa(fazer):
    with pytest.raises(Recusa) as r:
        fazer()
    return r.value.motivo


# ---------- código e entrada ----------
def test_codigo_e_curto_e_sem_letras_que_se_confundem(salas):
    vistos = {salas.criar("A", 0, "w", "classico", f"10.0.{i}.1")[0].codigo for i in range(200)}
    assert len(vistos) == 200
    assert all(len(c) == 6 and set(c) <= set(protocolo.ALFABETO) for c in vistos)
    assert not set(protocolo.ALFABETO) & set("0O1ILBDPTVMNFSGZ")


@pytest.mark.parametrize("digitado", ["ace4k7", " ACE 4K7 ", "ace-4k7"])
def test_codigo_digitado_de_varias_formas(digitado):
    assert protocolo.normalizar_codigo(digitado) == "ACE4K7"


def test_terceira_pessoa_encontra_a_sala_cheia(salas):
    sala, *_ = mesa(salas)
    assert recusa(lambda: salas.entrar(sala.codigo, "Caio", "3.3.3.3")) == "sala_cheia"


def test_codigo_errado(salas):
    assert recusa(lambda: salas.entrar("AAAAAA", "Caio", "3.3.3.3")) == "codigo_errado"


def test_sala_sem_amigo_vence(salas, hora):
    sala, _ = salas.criar("Ana", 0, "w", "classico", "1.1.1.1")
    hora.t += protocolo.ESPERA_AMIGO + 1
    salas.tique()
    assert recusa(lambda: salas.entrar(sala.codigo, "Bia", "2.2.2.2")) == "sala_vencida"


def test_cor_sorteada_da_cores_diferentes(salas):
    _, dono, amigo = mesa(salas, cor="sorteio")
    assert {dono, amigo} == {chess.WHITE, chess.BLACK}


def test_xadrez960_vem_com_posicao_960(salas):
    sala, *_ = mesa(salas, variante="960")
    assert sala.partida.t.chess960
    assert sala.estado(chess.WHITE)["chess960"]


@pytest.mark.parametrize(
    "sujo, limpo",
    [("  Ana   Lú  ", "Ana Lú"), ("", "Jogador"), ("a\nb\x00c\u202e", "a bc"), ("x" * 40, "x" * 16), (None, "Jogador")],
)
def test_nome_e_filtrado(sujo, limpo):
    assert protocolo.limpar_nome(sujo) == limpo


# ---------- lances ----------
def test_lance_ilegal_e_fora_da_vez_sao_recusados(salas):
    sala, *_ = mesa(salas)
    assert recusa(lambda: sala.lance(chess.BLACK, "e7e5", 0)) == "lance_recusado"
    assert recusa(lambda: sala.lance(chess.WHITE, "e2e5", 0)) == "lance_recusado"
    assert recusa(lambda: sala.lance(chess.WHITE, "lixo", 0)) == "lance_recusado"
    assert recusa(lambda: sala.lance(chess.WHITE, "e2e4", 7)) == "lance_recusado"  # repetido ou atrasado
    assert not sala.partida.t.move_stack


def test_lance_antes_do_amigo_chegar_e_recusado(salas):
    sala, _ = salas.criar("Ana", 0, "w", "classico", "1.1.1.1")
    assert recusa(lambda: sala.lance(chess.WHITE, "e2e4", 0)) == "lance_recusado"


def test_mate_encerra_e_nao_aceita_mais_lances(salas):
    sala, *_ = mesa(salas)
    lances(sala, "f2f3", "e7e5", "g2g4", "d8h4")
    estado = sala.estado(chess.WHITE)
    assert estado["fim"][0] == "Xeque-mate" and estado["fim"][2] is False
    assert recusa(lambda: sala.lance(chess.WHITE, "a2a3", 4)) == "lance_recusado"


# ---------- relógio ----------
def test_relogio_corre_para_quem_tem_a_vez_depois_do_primeiro_lance(salas, hora):
    sala, *_ = mesa(salas, relogio=3)  # 5 min
    hora.t += 20
    salas.tique()
    assert sala.estado(chess.WHITE)["tempo"] == [300_000, 300_000]
    lances(sala, "e2e4")
    hora.t += 12
    salas.tique()
    assert sala.estado(chess.WHITE)["tempo"] == [300_000, 288_000]


def test_tempo_esgotado_encerra_no_servidor(salas, hora):
    sala, *_ = mesa(salas, relogio=1)  # 1 min
    lances(sala, "e2e4")
    hora.t += 61
    assert sala in salas.tique()
    assert sala.estado(chess.WHITE)["fim"][0] == "Tempo esgotado"
    assert sala.estado(chess.WHITE)["fim"][2] is True


def test_lance_que_chega_depois_do_tempo_nao_vale(salas, hora):
    sala, *_ = mesa(salas, relogio=1)
    lances(sala, "e2e4")
    hora.t += 61
    assert recusa(lambda: sala.lance(chess.BLACK, "e7e5", 1)) == "lance_recusado"
    assert sala.estado(chess.WHITE)["fim"][0] == "Tempo esgotado"


# ---------- desistir, empate, revanche ----------
def test_desistir_vale_para_quem_clicou_mesmo_fora_da_vez(salas):
    sala, *_ = mesa(salas)
    sala.desistir(chess.BLACK)
    assert sala.estado(chess.WHITE)["fim"][2] is True


def test_empate_so_com_os_dois(salas):
    sala, *_ = mesa(salas)
    sala.empate(chess.WHITE)
    sala.empate(chess.WHITE)
    assert sala.estado(chess.BLACK)["empate"] == "w" and not sala.estado(chess.BLACK)["fim"]
    sala.empate(chess.BLACK)
    assert sala.estado(chess.WHITE)["fim"][0] == "Empate"


def test_proposta_de_empate_cai_com_recusa_ou_lance_do_outro(salas):
    sala, *_ = mesa(salas)
    sala.empate(chess.WHITE)
    sala.recusar(chess.BLACK)
    assert sala.estado(chess.WHITE)["empate"] is None
    lances(sala, "e2e4")
    sala.empate(chess.WHITE)
    lances(sala, "e7e5")
    assert sala.estado(chess.WHITE)["empate"] is None


def test_nao_da_para_ficar_insistindo_no_empate(salas):
    sala, *_ = mesa(salas)
    sala.empate(chess.WHITE)
    sala.recusar(chess.BLACK)
    sala.empate(chess.WHITE)
    assert sala.estado(chess.BLACK)["empate"] is None


def test_revanche_troca_as_cores(salas):
    sala, dono, amigo = mesa(salas, relogio=3)
    sala.desistir(dono)
    sala.revanche(dono)
    assert sala.estado(dono)["fim"]
    sala.revanche(amigo)
    novo_dono = sala.cor_de(0)
    assert novo_dono != dono
    estado = sala.estado(novo_dono)
    assert estado["partida"] == 2 and estado["lances"] == [] and estado["fim"] is None
    assert estado["nomes"] == ["Bia", "Ana"]


# ---------- queda, volta e abandono ----------
def test_quem_caiu_volta_com_a_chave(salas, hora):
    sala, dono, _ = mesa(salas)
    chave = sala.chave(dono)
    sala.desconectar(dono)
    estado = sala.estado(not dono)
    assert estado["conectado"] == [False, True] and estado["volta_em"] == protocolo.PRAZO_VOLTA
    hora.t += protocolo.PRAZO_VOLTA - 1
    salas.tique()
    _, cor = salas.voltar(sala.codigo, chave, "9.9.9.9")
    assert cor == dono and sala.estado(dono)["conectado"] == [True, True]


def test_chave_errada_nao_entra(salas):
    sala, *_ = mesa(salas)
    assert recusa(lambda: salas.voltar(sala.codigo, "chute", "3.3.3.3")) == "sala_vencida"


def test_quem_nao_volta_a_tempo_perde_por_abandono(salas, hora):
    sala, dono, amigo = mesa(salas)
    sala.desconectar(amigo)
    hora.t += protocolo.PRAZO_VOLTA + 1
    assert sala in salas.tique()
    fim = sala.estado(dono)["fim"]
    assert fim[0] == "Abandono" and fim[2] == dono


def test_se_os_dois_somem_ninguem_vence_e_a_sala_vence(salas, hora):
    sala, dono, amigo = mesa(salas)
    sala.desconectar(dono)
    sala.desconectar(amigo)
    hora.t += protocolo.PRAZO_VOLTA + 1
    salas.tique()
    assert sala.partida.fim() is None
    assert recusa(lambda: salas.entrar(sala.codigo, "Caio", "3.3.3.3")) == "sala_vencida"


def test_dono_que_cancela_apaga_a_sala(salas):
    sala, dono = salas.criar("Ana", 0, "w", "classico", "1.1.1.1")
    salas.sair(sala, dono)
    assert recusa(lambda: salas.entrar(sala.codigo, "Bia", "2.2.2.2")) == "sala_vencida"


# ---------- limites ----------
def test_quem_chuta_codigos_e_barrado_e_liberado_depois(salas, hora):
    sala, _ = salas.criar("Ana", 0, "w", "classico", "1.1.1.1")
    for _ in range(protocolo.TENTATIVAS):
        assert recusa(lambda: salas.entrar("AAAAAA", "x", "6.6.6.6")) == "codigo_errado"
    # nem o código certo passa enquanto durar o castigo
    assert recusa(lambda: salas.entrar(sala.codigo, "x", "6.6.6.6")) == "muitas_tentativas"
    hora.t += protocolo.JANELA_LIMITE + 1
    sala2, _ = salas.criar("Ana", 0, "w", "classico", "1.1.1.1")
    assert salas.entrar(sala2.codigo, "x", "6.6.6.6")


def test_limite_de_salas_por_endereco(salas):
    for _ in range(protocolo.SALAS_POR_ENDERECO):
        salas.criar("A", 0, "w", "classico", "7.7.7.7")
    assert recusa(lambda: salas.criar("A", 0, "w", "classico", "7.7.7.7")) == "muitas_tentativas"


def test_limite_total_de_salas(salas, monkeypatch):
    monkeypatch.setattr("servidor.sala.MAX_SALAS", 3)
    for i in range(3):
        salas.criar("A", 0, "w", "classico", f"8.8.8.{i}")
    assert recusa(lambda: salas.criar("A", 0, "w", "classico", "8.8.9.9")) == "servidor_cheio"


def test_enderecos_nao_ficam_guardados(salas, hora):
    salas.criar("A", 0, "w", "classico", "7.7.7.7")
    hora.t += protocolo.JANELA_LIMITE + 1
    salas.tique()
    assert not salas.tentativas.quem and not salas.criadas.quem


@pytest.mark.parametrize(
    "relogio, cor, variante", [(99, "w", "classico"), ("3", "w", "classico"), (0, "x", "classico"), (0, "w", "atomic")]
)
def test_pedido_de_sala_invalido(salas, relogio, cor, variante):
    assert recusa(lambda: salas.criar("A", relogio, cor, variante, "1.1.1.1")) == "invalido"


# ---------- achados da revisão ----------
def test_quem_tem_a_chave_volta_mesmo_com_o_endereco_barrado(salas):
    sala, dono, _ = mesa(salas)
    for _ in range(protocolo.TENTATIVAS):
        recusa(lambda: salas.entrar("AAAAAA", "x", "1.1.1.1"))
    sala.desconectar(dono)
    assert salas.voltar(sala.codigo, sala.chave(dono), "1.1.1.1")[1] == dono
    assert recusa(lambda: salas.voltar(sala.codigo, "chute", "1.1.1.1")) == "muitas_tentativas"


def test_pedido_de_revanche_cai_junto_com_quem_pediu(salas, hora):
    sala, dono, amigo = mesa(salas)
    sala.desistir(dono)
    sala.revanche(amigo)
    sala.desconectar(amigo)
    hora.t += 170
    sala.revanche(dono)
    assert sala.numero == 1 and sala.estado(dono)["fim"][0] == "Desistência"


def test_partida_sem_primeiro_lance_e_cancelada_sem_vencedor(salas, hora):
    sala, *_ = mesa(salas, relogio=3)
    hora.t += protocolo.PRIMEIRO_LANCE - 1
    assert sala not in salas.tique()
    hora.t += 2
    assert sala in salas.tique()
    titulo, _, vencedor = sala.estado(chess.WHITE)["fim"]
    assert titulo == "Partida cancelada" and vencedor is None
