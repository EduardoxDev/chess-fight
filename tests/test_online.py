"""Dois jogos abertos neste computador, jogando um contra o outro pelo servidor local."""

import time

import chess
import pygame
import pytest
from rede_local import Cabo, ServidorLocal, esperar

from chessfight import ajustes, ranking
from chessfight.app import App
from chessfight.online.cliente import MENSAGENS
from chessfight.partida import ARQUIVO, HISTORICO, Partida
from chessfight.telas.jogo_online import SESSAO, JogoOnline
from chessfight.telas.online import Online
from chessfight.texto import fonte
from servidor.sala import Recusa


class Jogador:
    """Um jogo aberto, com a sua própria pasta de dados."""

    def __init__(self, nome, pasta, url, monkeypatch):
        self.pasta, self.url, self.mp = pasta, url, monkeypatch
        self.usar()
        self.app = App()
        self.app.ajustes.nome_online = nome
        self.app.ajustes.animacao = 0
        self.superficie = pygame.Surface((900, 600))
        self.quadros = []

    def usar(self):
        self.mp.setenv("CHESSFIGHT_DADOS", str(self.pasta))
        self.mp.setenv("CHESSFIGHT_SERVIDOR", self.url)

    @property
    def tela(self):
        return self.app.tela

    def passo(self):
        self.usar()
        inicio = time.perf_counter()
        self.tela.atualizar(16)
        self.app.quadro(self.superficie, (-1, -1))
        self.quadros.append(time.perf_counter() - inicio)

    def abrir_online(self):
        self.usar()
        self.app.ir("online")
        return self.tela

    def clicar(self, casa):
        self.passo()
        ponto = self.tela.visao.centro(chess.parse_square(casa))
        for tipo in (pygame.MOUSEBUTTONDOWN, pygame.MOUSEBUTTONUP):
            self.tela.evento(pygame.event.Event(tipo, button=1, pos=ponto))

    def lance(self, de, para):
        self.clicar(de)
        self.clicar(para)


class Sala:
    def __init__(self, ana, bia):
        self.ana, self.bia = ana, bia

    def passo(self):
        self.ana.passo()
        self.bia.passo()

    def esperar(self, condicao, segundos=8):
        return esperar(condicao, segundos, self.passo)

    def lances(self, n):
        self.esperar(lambda: all(len(j.tela.p.notas) == n and not j.tela.pendente for j in (self.ana, self.bia)))


@pytest.fixture
def servidor():
    s = ServidorLocal()
    yield s
    s.parar()


@pytest.fixture
def abrir(tmp_path, monkeypatch):
    abertos = []

    def abrir(nome, url):
        j = Jogador(nome, tmp_path / nome, url, monkeypatch)
        abertos.append(j)
        return j

    yield abrir
    for j in abertos:
        conexao = getattr(j.tela, "conexao", None)
        if conexao:
            conexao.fechar(esperar=2)
    pygame.quit()
    fonte.cache_clear()


def sentar(ana, bia, relogio=3, cor=0, variante=0):
    """Ana cria, Bia entra com o código. Devolve a sala com os dois no tabuleiro."""
    ana.app.ajustes.online_relogio, ana.app.ajustes.online_cor = relogio, cor
    ana.app.ajustes.online_variante = variante
    criadora = ana.abrir_online()
    criadora.criar()
    mesa = Sala(ana, bia)
    esperar(lambda: criadora.esperando, passo=ana.passo)
    convidada = bia.abrir_online()
    convidada.trocar_aba(1)
    for letra in criadora.esperando["codigo"].lower():
        convidada.evento(pygame.event.Event(pygame.TEXTINPUT, text=letra))
    convidada.entrar()
    mesa.esperar(lambda: isinstance(ana.tela, JogoOnline) and isinstance(bia.tela, JogoOnline))
    return mesa


@pytest.fixture
def mesa(servidor, abrir):
    return sentar(abrir("Ana", servidor.url), abrir("Bia", servidor.url))


def test_partida_inteira_ate_o_mate(mesa):
    ana, bia = mesa.ana, mesa.bia
    assert not ana.tela.virado and bia.tela.virado
    bia.lance("e7", "e5")  # fora da vez: nada acontece
    for n, (quem, de, para) in enumerate(
        [(ana, "f2", "f3"), (bia, "e7", "e5"), (ana, "g2", "g4"), (bia, "d8", "h4")], 1
    ):
        quem.lance(de, para)
        mesa.lances(n)
    mesa.esperar(lambda: ana.tela.p.fim() and bia.tela.p.fim())
    assert ana.tela.p.fim() == ("Xeque-mate", "Bia venceu", False)
    for j in (ana, bia):
        j.usar()
        historico = ajustes.ler(HISTORICO, [])
        assert [(h["brancas"], h["pretas"], h["vencedor"]) for h in historico] == [("Ana", "Bia", False)]
        assert len(historico[0]["jogadas"]) == 4
        assert not ajustes.ler("ranking.json", {}) and not j.app.ajustes.placar  # nem rank nem placar
        assert j.tela.p.exportar_pgn(j.pasta).read_text(encoding="utf-8").count("Qh4#") == 1
    assert ranking.perfil("Ana")["rank"] == ranking.INICIAL


def test_partida_salva_no_computador_fica_intacta(servidor, abrir):
    ana = abrir("Ana", servidor.url)
    local = Partida()
    local.jogar(local.t.parse_san("d4"))
    local.guardar()
    mesa = sentar(ana, abrir("Bia", servidor.url))
    mesa.ana.lance("e2", "e4")
    mesa.lances(1)
    ana.usar()
    ana.app.encerrar()
    assert ajustes.ler(ARQUIVO, {})["jogadas"] == ["d2d4"]


def test_sem_dica_sem_desfazer(mesa):
    mesa.ana.lance("e2", "e4")
    mesa.lances(1)
    for tecla in (pygame.K_z, pygame.K_h):
        mesa.ana.tela.evento(pygame.event.Event(pygame.KEYDOWN, key=tecla, mod=0))
    mesa.passo()
    assert mesa.ana.tela.p.notas == ["e4"] and not mesa.ana.tela.pensando


def test_empate_recusado_depois_aceito(mesa):
    ana, bia = mesa.ana, mesa.bia
    ana.tela.empatar()
    mesa.esperar(lambda: bia.tela.estado["empate"] == "w")
    bia.tela.recusar()
    mesa.esperar(lambda: ana.tela.estado["empate"] is None)
    bia.tela.empatar()
    mesa.esperar(lambda: ana.tela.estado["empate"] == "b")
    ana.tela.empatar()
    mesa.esperar(lambda: ana.tela.p.fim() and bia.tela.p.fim())
    assert bia.tela.p.fim()[0] == "Empate"


def test_desistir_e_revanche_com_cores_trocadas(mesa):
    ana, bia = mesa.ana, mesa.bia
    bia.tela.desistir()
    bia.tela.desistir()  # confirma
    mesa.esperar(lambda: ana.tela.p.fim())
    assert ana.tela.p.fim()[2] is True
    ana.tela.revanche()
    mesa.esperar(lambda: bia.tela.estado["revanche"] == [True, False])
    bia.tela.revanche()
    mesa.esperar(lambda: not ana.tela.p.fim() and not bia.tela.p.fim())
    assert ana.tela.virado and not bia.tela.virado
    assert ana.tela.p.nomes == ("Bia", "Ana")
    bia.lance("e2", "e4")
    mesa.lances(1)
    ana.usar()
    assert len(ajustes.ler(HISTORICO, [])) == 1


def test_internet_cai_e_volta_no_meio(servidor, abrir):
    cabo = Cabo(servidor.porta)
    try:
        mesa = sentar(abrir("Ana", servidor.url), abrir("Bia", cabo.url))
        ana, bia = mesa.ana, mesa.bia
        ana.lance("e2", "e4")
        mesa.lances(1)
        cabo.cortar()
        mesa.esperar(lambda: bia.tela.caiu and ana.tela.estado["conectado"] == [True, False])
        assert 0 < ana.tela.volta_ate - time.monotonic() <= 180
        assert not bia.tela.pode_mexer()
        time.sleep(1.5)  # algumas tentativas de voltar falham
        cabo.voltar()
        mesa.esperar(lambda: not bia.tela.caiu and ana.tela.estado["conectado"] == [True, True], 15)
        bia.lance("e7", "e5")
        mesa.lances(2)
        assert ana.tela.p.t.fen() == bia.tela.p.t.fen()
    finally:
        cabo.parar()


def test_fechar_o_jogo_e_voltar_para_a_mesma_partida(servidor, abrir):
    mesa = sentar(abrir("Ana", servidor.url), abrir("Bia", servidor.url))
    ana, bia = mesa.ana, mesa.bia
    ana.lance("e2", "e4")
    mesa.lances(1)
    bia.usar()
    bia.app.encerrar()  # fechou o jogo
    esperar(lambda: ana.tela.estado["conectado"] == [True, False], passo=ana.passo)

    de_novo = bia.abrir_online()  # abriu outra vez
    assert isinstance(de_novo, Online) and de_novo.sessao
    de_novo.voltar_a_partida()
    esperar(lambda: isinstance(bia.tela, JogoOnline), passo=bia.passo)
    assert bia.tela.p.notas == ["e4"] and bia.tela.virado
    bia.lance("c7", "c5")
    mesa.lances(2)


def test_sair_pelo_menu_pede_confirmacao_e_guarda_a_volta(mesa):
    bia = mesa.bia
    bia.usar()
    bia.tela.sair_para_menu()
    assert isinstance(bia.tela, JogoOnline) and bia.tela.saindo
    bia.tela.sair_para_menu()
    assert type(bia.tela).__name__ == "Inicio"
    assert ajustes.ler(SESSAO, {})["codigo"]


def test_tela_nao_congela_com_rede_lenta_ou_parada(servidor, abrir):
    cabo = Cabo(servidor.porta, atraso=0.6)
    try:
        mesa = sentar(abrir("Ana", cabo.url), abrir("Bia", servidor.url))
        ana = mesa.ana
        ana.passo()
        ana.quadros.clear()
        ana.lance("e2", "e4")
        assert ana.tela.p.notas == ["e4"] and ana.tela.pendente  # aparece na hora, sem esperar a resposta
        mesa.lances(1)
        cabo.congelado = True  # a rede para sem avisar
        mesa.esperar(lambda: ana.tela.caiu, 25)
        assert max(ana.quadros) < 0.25, max(ana.quadros)
    finally:
        cabo.parar()


def test_conectar_a_um_servidor_mudo_nao_trava_a_tela(abrir):
    cabo = Cabo(1)  # aceita e não responde
    cabo.congelado = True
    try:
        ana = abrir("Ana", cabo.url)
        tela = ana.abrir_online()
        inicio = time.perf_counter()
        tela.criar()
        for _ in range(30):
            ana.passo()
        assert time.perf_counter() - inicio < 2 and tela.conexao
        tela.cancelar()
        assert not tela.conexao
    finally:
        cabo.parar()


@pytest.mark.parametrize("codigo, motivo", [("AAAAAA", "codigo_errado")])
def test_mensagem_de_codigo_errado(servidor, abrir, codigo, motivo):
    ana = abrir("Ana", servidor.url)
    tela = ana.abrir_online()
    tela.codigo = codigo
    tela.entrar()
    esperar(lambda: tela.mensagem, passo=ana.passo)
    assert tela.mensagem == MENSAGENS[motivo] and not tela.conexao


def test_sem_servidor_publicado_o_jogo_avisa_e_o_resto_funciona(abrir):
    ana = abrir("Ana", "")
    tela = ana.abrir_online()
    ana.passo()
    assert not tela.url and not tela.conexao
    tela.evento(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, mod=0))
    assert not tela.conexao


def test_nada_de_rede_antes_de_abrir_o_online(abrir, monkeypatch):
    import socket

    def proibido(*a, **k):
        raise AssertionError("o jogo abriu uma conexão sozinho")

    monkeypatch.setattr(socket, "getaddrinfo", proibido)
    monkeypatch.setattr(socket.socket, "connect", proibido)
    ana = abrir("Ana", "wss://exemplo.invalid")
    for tela in ("inicio", "nova", "aprender", "novidades", "competir", "partidas", "desafios"):
        ana.app.ir(tela)
        ana.passo()
    ana.abrir_online()  # só abrir a tela também não conecta
    ana.passo()


def test_copiar_o_codigo(servidor, abrir, monkeypatch):
    copiado = []
    monkeypatch.setattr(pygame.scrap, "put_text", copiado.append)
    ana = abrir("Ana", servidor.url)
    tela = ana.abrir_online()
    tela.criar()
    esperar(lambda: tela.esperando, passo=ana.passo)
    tela.copiar()
    assert copiado == [tela.esperando["codigo"]]
    tela.cancelar()
    assert not ajustes.ler(SESSAO, {})


def test_xadrez960_chega_igual_para_os_dois(servidor, abrir):
    mesa = sentar(abrir("Ana", servidor.url), abrir("Bia", servidor.url), variante=1)
    assert mesa.ana.tela.p.t.chess960
    assert mesa.ana.tela.p.t.board_fen() == mesa.bia.tela.p.t.board_fen()


@pytest.mark.parametrize(
    "estragado",
    [
        {"conectado": None},
        {"saiu": [1]},
        {"revanche": "sim"},
        {"relogio": 99},
        {"voce": "x"},
        {"lances": ["a1a8"]},
        {"codigo": 5},
        {"volta_em": "já"},
        {"tempo": ["a", 1]},
        {"fim": [1]},
        {"empate": 3},
        {"partida": None},
    ],
)
def test_resposta_estragada_do_servidor_nao_derruba_o_jogo(mesa, estragado):
    ana = mesa.ana
    ana.tela.conexao.eventos.put({**ana.tela.estado, **estragado})
    ana.passo()
    assert ana.tela.acabou == MENSAGENS["invalido"]
    ana.passo()


def test_espera_com_resposta_estragada_mostra_aviso(servidor, abrir):
    ana = abrir("Ana", servidor.url)
    tela = ana.abrir_online()
    tela.criar()
    esperar(lambda: tela.esperando, passo=ana.passo)
    tela.conexao.eventos.put({**tela.esperando, "relogio": "muito"})
    ana.passo()
    assert tela.mensagem == MENSAGENS["invalido"] and not tela.conexao


def test_clique_duplo_na_revanche_nao_trava_a_partida_nova(mesa):
    ana, bia = mesa.ana, mesa.bia
    ana.tela.desistir()
    ana.tela.desistir()
    mesa.esperar(lambda: bia.tela.p.fim())
    bia.tela.revanche()
    mesa.esperar(lambda: ana.tela.estado["revanche"] == [False, True])
    ana.tela.revanche()
    ana.tela.revanche()
    mesa.esperar(lambda: not ana.tela.p.fim() and not bia.tela.p.fim())
    time.sleep(0.3)
    mesa.passo()
    assert not ana.tela.acabou
    bia.lance("e2", "e4")  # Bia agora tem as brancas
    mesa.lances(1)


def test_reconexao_recusada_nao_reinicia_a_contagem(servidor, abrir, monkeypatch):
    cabo = Cabo(servidor.porta)
    try:
        mesa = sentar(abrir("Ana", servidor.url), abrir("Bia", cabo.url))
        bia = mesa.bia

        def cheio(*a):
            raise Recusa("servidor_cheio")

        monkeypatch.setattr(servidor.servidor.salas, "voltar", cheio)  # liga, recusa e fecha, várias vezes
        cabo.cortar()
        mesa.esperar(lambda: bia.tela.caiu)
        caiu_em, avisos = bia.tela.caiu_em, []
        original = bia.tela.receber
        bia.tela.receber = lambda m: (avisos.append(m["tipo"]), original(m))
        cabo.voltar()
        for _ in range(250):
            mesa.passo()
            time.sleep(0.02)
        assert "caiu" not in avisos and bia.tela.caiu_em == caiu_em
        monkeypatch.undo()
        bia.usar()
        mesa.esperar(lambda: not bia.tela.caiu, 15)
    finally:
        cabo.parar()


def test_sem_conexao_desistir_fica_desligado(servidor, abrir):
    cabo = Cabo(servidor.porta)
    try:
        mesa = sentar(abrir("Ana", servidor.url), abrir("Bia", cabo.url))
        bia = mesa.bia
        cabo.cortar()
        mesa.esperar(lambda: bia.tela.caiu)
        bia.tela.desistir()
        assert not bia.tela.confirmar
    finally:
        cabo.parar()


def test_janela_substituida_nao_apaga_a_partida_aberta(mesa):
    bia = mesa.bia
    bia.tela.conexao.eventos.put({"tipo": "erro", "motivo": "outra_janela"})
    bia.passo()
    bia.usar()
    bia.tela.sair_para_menu()
    assert ajustes.ler(SESSAO, {})["codigo"]


def test_criar_outra_sala_com_partida_aberta_pede_um_segundo_clique(mesa):
    bia = mesa.bia
    bia.usar()
    bia.tela.sair_para_menu()
    bia.tela.sair_para_menu()
    tela = bia.abrir_online()
    tela.criar()
    assert not tela.conexao and "partida aberta" in tela.mensagem
    tela.esquecer()
    assert tela.sessao  # o primeiro clique só avisa
    tela.criar()
    assert tela.conexao
