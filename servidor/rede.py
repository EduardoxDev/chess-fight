"""A parte de rede do servidor: WebSocket, limites por endereço e a verificação de saúde em /saude.

O servidor não grava nada em disco e não registra endereços.
"""

import asyncio
import contextlib
import ipaddress
import json
import logging
import os
import time
from http import HTTPStatus

from websockets.asyncio.server import serve
from websockets.exceptions import ConnectionClosed

from chessfight.online import protocolo

from .limites import Balde
from .sala import Recusa, Salas

MAX_CONEXOES = 800
CONEXOES_POR_ENDERECO = 8
TETO_POR_ENDERECO = 32  # acima de 8, só passa quem está voltando para a própria partida
PRIMEIRA_MENSAGEM = 10  # segundos para dizer o que quer
TAXA, RAJADA = 8, 24  # mensagens por segundo, por conexão
ENTRADAS = ("criar", "entrar", "voltar")

log = logging.getLogger("chessfight.servidor")


class Servidor:
    def __init__(self, salas=None, cabecalho_ip=None, saltos=None):
        self.salas = salas or Salas(time.monotonic)
        # atrás de um proxy, o endereço de quem joga vem num cabeçalho; sem proxy, nenhum cabeçalho é acreditado
        self.cabecalho_ip = cabecalho_ip if cabecalho_ip is not None else os.environ.get("CABECALHO_IP", "")
        self.saltos = saltos or int(os.environ.get("SALTOS_PROXY", "1"))
        self.ligados = {}  # código -> {cor: conexão}
        self.por_endereco = {}
        self.total = 0

    def endereco(self, ws):
        ip = ""
        if self.cabecalho_ip:
            # o proxy acrescenta no fim; o que vier antes pode ter sido inventado por quem conectou
            partes = [p.strip() for v in ws.request.headers.get_all(self.cabecalho_ip) for p in v.split(",")]
            if len(partes) >= self.saltos:
                ip = partes[-self.saltos]
        try:
            achado = ipaddress.ip_address(ip or ws.remote_address[0])
        except (ValueError, TypeError, IndexError):
            return "desconhecido"
        if achado.version == 6:  # uma casa costuma receber um bloco inteiro de endereços IPv6
            return str(ipaddress.ip_network(f"{achado}/56", strict=False))
        return str(achado)

    def saude(self, ws, pedido):
        if pedido.path == "/saude":
            return ws.respond(HTTPStatus.OK, "ok\n")
        return None

    async def mandar(self, ws, mensagem):
        with contextlib.suppress(ConnectionClosed):
            await ws.send(json.dumps(mensagem, ensure_ascii=False))

    async def avisar(self, sala):
        """Manda o estado da sala para quem está ligado nela."""
        envios = [self.mandar(ws, sala.estado(cor)) for cor, ws in self.cores(sala)]
        # um jogo que parou de ler não pode atrasar o outro
        if envios:
            await asyncio.wait([asyncio.ensure_future(e) for e in envios], timeout=2)

    def cores(self, sala):
        return [(sala.cor_de(i), ws) for i, ws in list(self.ligados.get(sala.codigo, {}).items())]

    async def atender(self, ws):
        endereco = self.endereco(ws)
        if self.total >= MAX_CONEXOES or self.por_endereco.get(endereco, 0) >= TETO_POR_ENDERECO:
            await self.mandar(ws, {"tipo": "erro", "motivo": "servidor_cheio"})
            return
        self.total += 1
        self.por_endereco[endereco] = self.por_endereco.get(endereco, 0) + 1
        try:
            await self.conversar(ws, endereco)
        except ConnectionClosed:
            pass
        finally:
            self.total -= 1
            self.por_endereco[endereco] -= 1
            if not self.por_endereco[endereco]:
                del self.por_endereco[endereco]

    @staticmethod
    def ler(texto):
        try:
            m = json.loads(texto)
        except (ValueError, RecursionError):
            return None
        return m if isinstance(m, dict) and isinstance(m.get("tipo"), str) else None

    async def conversar(self, ws, endereco):
        try:
            primeira = self.ler(await asyncio.wait_for(ws.recv(), PRIMEIRA_MENSAGEM))
        except asyncio.TimeoutError:  # noqa: UP041 - no Python 3.10 é outra classe
            return
        if not primeira or primeira["tipo"] not in ENTRADAS:
            await self.mandar(ws, {"tipo": "erro", "motivo": "invalido"})
            return
        if primeira.get("v") != protocolo.PROTOCOLO:
            await self.mandar(ws, {"tipo": "erro", "motivo": "versao", "servidor": protocolo.PROTOCOLO})
            return
        if primeira["tipo"] != "voltar" and self.por_endereco[endereco] > CONEXOES_POR_ENDERECO:
            await self.mandar(ws, {"tipo": "erro", "motivo": "servidor_cheio"})
            return
        try:
            sala, cor = self.abrir(primeira, endereco)
        except Recusa as r:
            await self.mandar(ws, {"tipo": "erro", "motivo": r.motivo})
            return

        # guarda pelo lugar na sala (dono ou amigo): a cor troca a cada revanche
        lugar = sala.indice(cor)
        ligados = self.ligados.setdefault(sala.codigo, {})
        antigo, ligados[lugar] = ligados.get(lugar), ws
        if antigo:  # voltou antes de o servidor notar a queda
            await antigo.close(4000, "outra conexao")
        try:
            await self.mandar(ws, {"tipo": "sala", "codigo": sala.codigo, "chave": sala.jogadores[lugar].chave})
            await self.avisar(sala)
            balde = Balde(TAXA, RAJADA, time.monotonic)
            async for texto in ws:
                if not balde.gastar():
                    await ws.close(1008, "mensagens demais")
                    break
                m = self.ler(texto)
                if not m:
                    await ws.close(1003, "mensagem invalida")
                    break
                if m["tipo"] == "sair":
                    self.salas.sair(sala, sala.cor_de(lugar))
                    break
                await self.agir(ws, sala, sala.cor_de(lugar), m)
        finally:
            if ligados.get(lugar) is ws:
                del ligados[lugar]
                sala.desconectar(sala.cor_de(lugar))
                await self.avisar(sala)
            if not ligados and self.ligados.get(sala.codigo) is ligados:
                del self.ligados[sala.codigo]

    def abrir(self, m, endereco):
        if m["tipo"] == "criar":
            return self.salas.criar(m.get("nome"), m.get("relogio"), m.get("cor"), m.get("variante"), endereco)
        if m["tipo"] == "entrar":
            return self.salas.entrar(m.get("codigo"), m.get("nome"), endereco)
        return self.salas.voltar(m.get("codigo"), m.get("chave"), endereco)

    async def agir(self, ws, sala, cor, m):
        tipo = m["tipo"]
        try:
            if tipo == "lance":
                sala.lance(cor, m.get("lance"), m.get("n"))
            elif tipo == "desistir":
                sala.desistir(cor)
            elif tipo == "empate":
                sala.empate(cor)
            elif tipo == "recusar":
                sala.recusar(cor)
            elif tipo == "revanche":
                sala.revanche(cor, m.get("partida"))
            else:
                raise Recusa("invalido")
        except Recusa as r:
            await self.mandar(ws, {"tipo": "erro", "motivo": r.motivo})
            await self.mandar(ws, sala.estado(cor))  # o jogo se acerta com o servidor
            return
        await self.avisar(sala)

    async def vigiar(self, intervalo=0.25):
        """Relógio, abandono e salas vencidas."""
        while True:
            await asyncio.sleep(intervalo)
            try:
                for sala in self.salas.tique():
                    await self.avisar(sala)
                for codigo in [c for c in self.ligados if c not in self.salas.abertas]:
                    for ws in list(self.ligados.get(codigo, {}).values()):
                        await self.mandar(ws, {"tipo": "erro", "motivo": "sala_vencida"})
                        await ws.close()
            except Exception:  # um erro numa sala não pode parar o relógio de todas
                log.exception("erro na vigia")

    @contextlib.asynccontextmanager
    async def no_ar(self, host="127.0.0.1", porta=8765, ssl=None):
        async with serve(
            self.atender,
            host,
            porta,
            ssl=ssl,
            process_request=self.saude,
            origins=[None],  # páginas da web não conectam; o jogo não manda Origin
            max_size=protocolo.MAX_MENSAGEM,
            max_queue=8,
            ping_interval=10,
            ping_timeout=10,
            close_timeout=3,
            server_header=None,
        ) as servidor:
            vigia = asyncio.ensure_future(self.vigiar())
            try:
                yield servidor
            finally:
                vigia.cancel()
