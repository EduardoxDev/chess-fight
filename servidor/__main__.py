"""python -m servidor

Variáveis de ambiente: PORT (8765), HOST (0.0.0.0), CABECALHO_IP e SALTOS_PROXY (atrás de um proxy),
CERTIFICADO e CHAVE_TLS (quando não há proxy cuidando da conexão cifrada).
"""

import asyncio
import logging
import os
import ssl

from .rede import Servidor


async def rodar():
    contexto = None
    if os.environ.get("CERTIFICADO"):
        contexto = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        contexto.load_cert_chain(os.environ["CERTIFICADO"], os.environ.get("CHAVE_TLS"))
    host, porta = os.environ.get("HOST", "0.0.0.0"), int(os.environ.get("PORT", "8765"))
    async with Servidor().no_ar(host, porta, contexto) as servidor:
        print(f"Servidor do Chess Fight ouvindo em {host}:{porta}", flush=True)
        await servidor.serve_forever()


def principal():
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(name)s: %(message)s")
    # os avisos da biblioteca de rede podem trazer dados de quem conectou: nada disso vai para o log
    logging.getLogger("websockets").setLevel(logging.CRITICAL)
    try:
        asyncio.run(rodar())
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    principal()
