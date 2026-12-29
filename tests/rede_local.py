"""Um servidor de verdade neste computador, e um "cabo" no meio para atrasar, cortar ou congelar."""

import asyncio
import contextlib
import threading
import time

from servidor.rede import Servidor


class EmSegundoPlano:
    def __init__(self):
        self.laco = asyncio.new_event_loop()
        self.linha = threading.Thread(target=self.laco.run_forever, daemon=True)
        self.linha.start()

    def rodar(self, corotina):
        return asyncio.run_coroutine_threadsafe(corotina, self.laco).result(10)

    def parar(self):
        async def cancelar():
            for tarefa in asyncio.all_tasks():
                if tarefa is not asyncio.current_task():
                    tarefa.cancel()

        self.rodar(cancelar())
        self.laco.call_soon_threadsafe(self.laco.stop)
        self.linha.join(5)


class ServidorLocal(EmSegundoPlano):
    def __init__(self, **opcoes):
        super().__init__()
        self.servidor = Servidor(**opcoes)
        self.porta = self.rodar(self.subir())
        self.url = f"ws://127.0.0.1:{self.porta}"

    async def subir(self):
        self.contexto = self.servidor.no_ar("127.0.0.1", 0)
        no_ar = await self.contexto.__aenter__()
        return no_ar.sockets[0].getsockname()[1]

    def parar(self):
        self.rodar(self.contexto.__aexit__(None, None, None))
        super().parar()


class Cabo(EmSegundoPlano):
    """Fica entre um jogo e o servidor."""

    def __init__(self, porta_do_servidor, atraso=0.0):
        super().__init__()
        self.destino, self.atraso = porta_do_servidor, atraso
        self.sem_rede = self.congelado = False
        self.abertas = set()
        self.porta = self.rodar(self.subir())
        self.url = f"ws://127.0.0.1:{self.porta}"

    async def subir(self):
        servidor = await asyncio.start_server(self.ligar, "127.0.0.1", 0)
        return servidor.sockets[0].getsockname()[1]

    async def ligar(self, leitor, escritor):
        if self.sem_rede:
            escritor.close()
            return
        outro_leitor, outro_escritor = await asyncio.open_connection("127.0.0.1", self.destino)
        self.abertas |= {escritor, outro_escritor}
        await asyncio.gather(self.passar(leitor, outro_escritor), self.passar(outro_leitor, escritor))

    async def passar(self, de, para):
        with contextlib.suppress(OSError):
            while dados := await de.read(4096):
                if self.congelado:
                    continue  # engole tudo, como uma rede que parou sem avisar
                await asyncio.sleep(self.atraso)
                para.write(dados)
                await para.drain()
        para.close()

    def cortar(self):
        """A internet caiu: derruba o que está aberto e recusa conexões novas."""
        self.sem_rede = True
        self.laco.call_soon_threadsafe(lambda: [e.close() for e in self.abertas])

    def voltar(self):
        self.sem_rede = self.congelado = False


def esperar(condicao, segundos=8, passo=None):
    """Roda `passo` (o laço do jogo) até a condição valer."""
    fim = time.monotonic() + segundos
    while time.monotonic() < fim:
        if passo:
            passo()
        if valor := condicao():
            return valor
        time.sleep(0.02)
    raise AssertionError("demorou demais")
