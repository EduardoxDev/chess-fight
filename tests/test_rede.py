"""O servidor de verdade, pela rede deste computador: entradas, mensagens ruins e limites."""

import json
import socket
import threading
import time
import urllib.request

import pytest
from rede_local import Cabo, ServidorLocal, esperar
from websockets.exceptions import ConnectionClosed, InvalidStatus
from websockets.sync.client import connect

from chessfight.online import protocolo
from chessfight.online.cliente import Conexao, endereco_valido, motivo_da_falha


@pytest.fixture
def servidor():
    s = ServidorLocal(cabecalho_ip="x-teste", saltos=1)
    yield s
    s.parar()


def ligar(servidor, endereco="1.1.1.1", **opcoes):
    return connect(servidor.url, additional_headers={"x-teste": endereco}, **opcoes)


def falar(ws, **mensagem):
    ws.send(json.dumps({"v": protocolo.PROTOCOLO, **mensagem}))


def ouvir(ws, tipo=None):
    while True:
        m = json.loads(ws.recv(timeout=5))
        if tipo is None or m["tipo"] == tipo:
            return m


def criar(ws, **mudar):
    falar(ws, **{"tipo": "criar", "nome": "Ana", "relogio": 3, "cor": "w", "variante": "classico", **mudar})


def nova_sala(ws):
    criar(ws)
    sala = ouvir(ws, "sala")
    ouvir(ws, "estado")
    return sala["codigo"], sala["chave"]


def test_saude(servidor):
    with urllib.request.urlopen(f"http://127.0.0.1:{servidor.porta}/saude", timeout=5) as r:
        assert r.status == 200 and r.read() == b"ok\n"


def test_partida_pela_rede(servidor):
    with ligar(servidor) as ana, ligar(servidor, "2.2.2.2") as bia:
        codigo, _ = nova_sala(ana)
        falar(bia, tipo="entrar", nome="Bia<script>", codigo=codigo.lower())
        estado = ouvir(bia, "estado")
        assert estado["comecou"] and estado["voce"] == "b" and estado["nomes"] == ["Ana", "Biascript"]
        assert ouvir(ana, "estado")["comecou"]
        falar(ana, tipo="lance", lance="e2e4", n=0)
        assert ouvir(bia, "estado")["lances"] == ["e2e4"]


def test_lance_ilegal_ou_fora_da_vez_volta_como_erro_e_estado(servidor):
    with ligar(servidor) as ana, ligar(servidor, "2.2.2.2") as bia:
        codigo, _ = nova_sala(ana)
        falar(bia, tipo="entrar", codigo=codigo)
        ouvir(bia, "estado")
        for lance in ("e7e5", "a1a8", None, 5):
            falar(bia, tipo="lance", lance=lance, n=0)
            assert ouvir(bia)["motivo"] == "lance_recusado"
            assert ouvir(bia)["lances"] == []


def test_duas_pessoas_entrando_juntas_so_uma_senta(servidor):
    with ligar(servidor) as ana:
        codigo, _ = nova_sala(ana)
        respostas, juntos = [], threading.Barrier(2)

        def entrar(endereco):
            with ligar(servidor, endereco) as ws:
                juntos.wait(5)
                falar(ws, tipo="entrar", codigo=codigo)
                respostas.append(ouvir(ws))
                juntos.wait(5)

        linhas = [threading.Thread(target=entrar, args=(f"3.3.3.{i}",)) for i in range(2)]
        for t in linhas:
            t.start()
        for t in linhas:
            t.join(10)
        assert sorted(r["tipo"] for r in respostas) == ["erro", "sala"]
        assert next(r for r in respostas if r["tipo"] == "erro")["motivo"] == "sala_cheia"


@pytest.mark.parametrize("lixo", ["não é json", "[1, 2]", '{"sem": "tipo"}', '{"tipo": "lance"}', "[" * 900])
def test_primeira_mensagem_invalida(servidor, lixo):
    with ligar(servidor) as ws:
        ws.send(lixo)
        assert ouvir(ws)["motivo"] == "invalido"


def test_mensagem_grande_demais_derruba(servidor):
    with ligar(servidor) as ws:
        ws.send("x" * (protocolo.MAX_MENSAGEM + 1))
        with pytest.raises(ConnectionClosed) as e:
            ws.recv(timeout=5)
        assert e.value.rcvd.code == 1009


def test_enxurrada_de_mensagens_derruba(servidor):
    with ligar(servidor) as ws:
        nova_sala(ws)
        with pytest.raises(ConnectionClosed) as e:
            for _ in range(200):
                falar(ws, tipo="empate")
            while True:
                ws.recv(timeout=5)
        assert e.value.rcvd.code == 1008


def test_versao_diferente_recebe_aviso(servidor):
    with ligar(servidor) as ws:
        ws.send(json.dumps({"v": 99, "tipo": "criar"}))
        resposta = ouvir(ws)
        assert resposta["motivo"] == "versao" and resposta["servidor"] == protocolo.PROTOCOLO


def test_adivinhar_codigos_e_barrado_mesmo_abrindo_conexoes_novas(servidor):
    motivos = []
    for i in range(protocolo.TENTATIVAS + 3):
        with ligar(servidor, "6.6.6.6") as ws:
            falar(ws, tipo="entrar", codigo=f"AAAA{i:02d}")
            motivos.append(ouvir(ws)["motivo"])
    assert motivos.count("codigo_errado") == protocolo.TENTATIVAS
    assert set(motivos[protocolo.TENTATIVAS :]) == {"muitas_tentativas"}


def test_o_endereco_que_vale_e_o_que_o_proxy_acrescentou(servidor):
    """Quem conecta pode inventar o começo do cabeçalho; mudar isso não zera o limite."""
    motivos = []
    for i in range(protocolo.TENTATIVAS + 1):
        with ligar(servidor, f"10.0.0.{i}, 6.6.6.7") as ws:
            falar(ws, tipo="entrar", codigo="AAAAAA")
            motivos.append(ouvir(ws)["motivo"])
    assert motivos[-1] == "muitas_tentativas"


def test_conexoes_demais_do_mesmo_endereco(servidor):
    abertas = [ligar(servidor, "7.7.7.7").__enter__() for _ in range(8)]
    try:
        with ligar(servidor, "7.7.7.7") as ws:
            criar(ws)
            assert ouvir(ws)["motivo"] == "servidor_cheio"
    finally:
        for ws in abertas:
            ws.close()
    with ligar(servidor, "7.7.7.7") as ws:  # fechou, liberou
        assert nova_sala(ws)


def test_pagina_da_web_nao_conecta(servidor):
    with pytest.raises(InvalidStatus):
        ligar(servidor, origin="https://exemplo.com")


def test_voltar_com_a_chave_toma_o_lugar_da_conexao_antiga(servidor):
    with ligar(servidor) as ana, ligar(servidor, "2.2.2.2") as bia:
        codigo, chave = nova_sala(ana)
        falar(bia, tipo="entrar", codigo=codigo)
        ouvir(bia, "estado")
        with ligar(servidor) as ana2:
            falar(ana2, tipo="voltar", codigo=codigo, chave=chave)
            assert ouvir(ana2, "estado")["voce"] == "w"
            with pytest.raises(ConnectionClosed):
                while True:
                    ana.recv(timeout=5)
            assert ouvir(bia, "estado")["conectado"] == [True, True]


@pytest.mark.parametrize(
    "url, vale",
    [
        ("wss://xadrez.example.com", True),
        ("ws://127.0.0.1:8765", True),
        ("ws://xadrez.example.com", False),  # sem cifra pela internet, nunca
        ("https://xadrez.example.com", False),
        ("", False),
        (None, False),
    ],
)
def test_so_conexao_cifrada_fora_do_computador(url, vale):
    assert bool(endereco_valido(url)) == vale


def test_frases_de_falha():
    assert motivo_da_falha(socket.gaierror(11001, "x")) == "sem_internet"
    assert motivo_da_falha(ConnectionRefusedError()) == "servidor_fora"


def test_servidor_fora_do_ar_vira_aviso():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        porta = s.getsockname()[1]
    c = Conexao(f"ws://127.0.0.1:{porta}", {"tipo": "criar"})
    c.start()
    assert esperar(lambda: not c.eventos.empty() and c.eventos.get(), 30) == {"tipo": "erro", "motivo": "servidor_fora"}


def test_revanche_repetida_ou_de_partida_antiga_nao_vira_erro(servidor):
    with ligar(servidor) as ana, ligar(servidor, "2.2.2.2") as bia:
        codigo, _ = nova_sala(ana)
        falar(bia, tipo="entrar", codigo=codigo)
        ouvir(bia, "estado")
        falar(ana, tipo="desistir")
        falar(ana, tipo="revanche", partida=1)
        falar(bia, tipo="revanche", partida=1)
        falar(bia, tipo="revanche", partida=1)  # o segundo clique chega com a partida nova já aberta
        falar(bia, tipo="lance", lance="e2e4", n=0)
        while True:
            m = ouvir(bia)
            assert m["tipo"] != "erro", m
            if m["tipo"] == "estado" and m["lances"] == ["e2e4"]:
                break


def test_voltar_passa_mesmo_com_o_endereco_cheio(servidor):
    with ligar(servidor, "7.7.7.8") as ana:
        codigo, chave = nova_sala(ana)
    abertas = [ligar(servidor, "7.7.7.8").__enter__() for _ in range(8)]
    try:
        with ligar(servidor, "7.7.7.8") as ws:
            falar(ws, tipo="voltar", codigo=codigo, chave=chave)
            assert ouvir(ws)["tipo"] == "sala"
    finally:
        for ws in abertas:
            ws.close()


def test_cancelar_antes_de_conectar_nao_entra_na_sala(servidor):
    with ligar(servidor) as ana:
        codigo, _ = nova_sala(ana)
        lento = Cabo(servidor.porta, atraso=0.5)
        c = Conexao(lento.url, {"tipo": "entrar", "codigo": codigo})
        c.start()
        time.sleep(0.2)
        c.fechar()  # a pessoa clicou em Cancelar com a conexão ainda abrindo
        c.join(8)
        time.sleep(0.8)
        lento.parar()
        with ligar(servidor, "2.2.2.2") as bia:
            falar(bia, tipo="entrar", codigo=codigo)
            assert ouvir(bia)["tipo"] == "sala"
