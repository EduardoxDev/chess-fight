"""A conexão com o servidor, numa linha separada: a tela só conversa com filas e nunca espera a rede."""

import json
import os
import queue
import socket
import threading
import time
from urllib.parse import urlsplit

from websockets.exceptions import ConnectionClosed, InvalidURI
from websockets.sync.client import connect

from ..arte import RECURSOS
from . import protocolo

SEM_REDE = {101, 113, 10051, 10065}  # "rede inalcançável" no Linux e no Windows
ABRIR = 75  # hospedagem gratuita pode levar um minuto para acordar
MAIOR_RESPOSTA = 64 * 1024

MENSAGENS = {
    "codigo_errado": "Esse código não existe. Confira letra por letra com quem criou a sala.",
    "sala_cheia": "Essa sala já tem duas pessoas.",
    "sala_vencida": "Essa sala venceu ou já foi fechada. Peça um código novo.",
    "sem_internet": "Sem internet. Confira a sua conexão e tente de novo.",
    "servidor_fora": "O servidor não respondeu. Tente de novo daqui a alguns minutos.",
    "servidor_cheio": "O servidor está cheio agora. Tente daqui a pouco.",
    "muitas_tentativas": "Muitas tentativas seguidas. Espere 10 minutos.",
    "versao_antiga": "Esta versão do jogo é antiga para o online. Baixe a mais nova para jogar.",
    "versao_nova": "O servidor ainda não aceita esta versão do jogo. Tente mais tarde.",
    "outra_janela": "Esta partida foi aberta em outra janela do jogo.",
    "invalido": "O servidor não entendeu o pedido.",
}


def endereco_valido(url):
    """Conexão cifrada sempre; sem cifra só dentro deste computador, para testes."""
    if not isinstance(url, str):
        return ""
    partes = urlsplit(url.strip())
    local = partes.hostname in ("127.0.0.1", "localhost", "::1")
    return url.strip() if partes.hostname and (partes.scheme == "wss" or (partes.scheme == "ws" and local)) else ""


def endereco_do_servidor():
    """O único lugar que diz onde está o servidor: recursos/servidor.json."""
    if "CHESSFIGHT_SERVIDOR" in os.environ:
        return endereco_valido(os.environ["CHESSFIGHT_SERVIDOR"])
    try:
        return endereco_valido(json.loads((RECURSOS / "servidor.json").read_text(encoding="utf-8"))["url"])
    except (OSError, ValueError, KeyError, TypeError):
        return ""


def motivo_da_falha(erro):
    if isinstance(erro, socket.gaierror) or getattr(erro, "errno", None) in SEM_REDE:
        return "sem_internet"
    if getattr(erro, "winerror", None) in SEM_REDE:
        return "sem_internet"
    return "servidor_fora"


class Conexao(threading.Thread):
    """`pedido` é a primeira mensagem (criar, entrar ou voltar).

    O que chega sai por `eventos`: as mensagens do servidor, mais {"tipo": "caiu"} e {"tipo": "erro"}.
    """

    def __init__(self, url, pedido):
        super().__init__(daemon=True)
        self.url, self.pedido = url, pedido
        self.eventos, self.saida = queue.Queue(), queue.Queue()
        self.parar = threading.Event()
        self.ligado = False
        self.sala = None  # (código, chave), depois que o servidor responde
        self.fora = False  # caiu e ainda não voltou

    def enviar(self, mensagem):
        """False quando não há conexão: nada fica guardado para ser mandado fora de hora."""
        if not self.ligado:
            return False
        self.saida.put(mensagem)
        return True

    def fechar(self, despedida=False, esperar=0):
        if despedida:
            self.enviar({"tipo": "sair"})
        self.parar.set()
        if esperar and self.is_alive():
            self.join(esperar)

    def erro(self, motivo):
        self.eventos.put({"tipo": "erro", "motivo": motivo})

    def run(self):
        desistir_em = 0.0  # até quando tentar voltar, contado da primeira queda
        pausa = 0.5
        while not self.parar.is_set():
            aberta = False
            try:
                with connect(
                    self.url,
                    open_timeout=10 if self.sala else ABRIR,
                    close_timeout=1,
                    ping_interval=5,
                    ping_timeout=10,
                    max_size=MAIOR_RESPOSTA,
                ) as ws:
                    aberta = True
                    try:
                        if not self.conversar(ws):
                            return
                    finally:
                        self.ligado = False
            except ConnectionClosed as e:
                if e.rcvd and e.rcvd.code == 4000:
                    return self.erro("outra_janela")
                if not self.sala:
                    return self.erro("servidor_fora")
            except InvalidURI:
                return self.erro("servidor_fora")
            except Exception as e:  # DNS, recusa, certificado, proxy: todos viram uma frase simples
                if not self.sala:
                    return self.erro("servidor_fora" if aberta else motivo_da_falha(e))
            if self.parar.is_set():
                return
            if not self.fora:  # um aviso por queda: tentativas recusadas não reiniciam a contagem
                self.fora = True
                self.eventos.put({"tipo": "caiu"})
                desistir_em = time.monotonic() + protocolo.PRAZO_VOLTA + 30
                pausa = 0.5
            elif time.monotonic() > desistir_em:
                return self.erro("sala_vencida")
            self.parar.wait(pausa)
            pausa = min(5, pausa * 2)

    def conversar(self, ws):
        """Até cair (exceção) ou acabar de vez (devolve False)."""
        pedido = {"tipo": "voltar", "codigo": self.sala[0], "chave": self.sala[1]} if self.sala else self.pedido
        while not self.saida.empty():  # o que sobrou de antes da queda não vale mais
            self.saida.get()
        if self.parar.is_set() and not self.sala:
            return False  # cancelou enquanto conectava: não entra em sala nenhuma
        ws.send(json.dumps({"v": protocolo.PROTOCOLO, **pedido}))
        self.ligado = True
        while True:
            while not self.saida.empty():
                ws.send(json.dumps(self.saida.get()))
            if self.parar.is_set():
                return False
            try:
                texto = ws.recv(timeout=0.05)
            except TimeoutError:
                continue
            try:
                m = json.loads(texto)
                tipo = m["tipo"]
                if tipo == "sala":
                    self.sala = str(m["codigo"]), str(m["chave"])
                if tipo == "estado":
                    self.fora = False
                if tipo == "erro" and m.get("motivo") == "versao":
                    m["motivo"] = "versao_antiga" if int(m["servidor"]) > protocolo.PROTOCOLO else "versao_nova"
            except (ValueError, KeyError, TypeError):
                self.erro("invalido")
                return False
            self.eventos.put(m)
            # sem sala não há o que continuar; sala vencida não volta
            fatal = ("sala_vencida", "versao_antiga", "versao_nova")
            if tipo == "erro" and (not self.sala or m.get("motivo") in fatal):
                return False
