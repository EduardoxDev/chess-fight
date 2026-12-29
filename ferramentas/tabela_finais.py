"""Consulta o banco de finais do Lichess (Syzygy) para os passos de lição marcados como `tabela`.

O resultado fica em `tests/dados/finais.json`, e os testes conferem as lições contra ele sem internet.
Rode de novo ao criar ou mudar uma lição de final: python ferramentas/tabela_finais.py
"""

import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from chessfight import licoes

DESTINO = RAIZ / "tests" / "dados" / "finais.json"


def consultar(fen):
    url = "https://tablebase.lichess.ovh/standard?fen=" + urllib.parse.quote(fen)
    pedido = urllib.request.Request(url, headers={"User-Agent": "chess-lesson-check"})
    for tentativa in range(4):
        try:
            with urllib.request.urlopen(pedido, timeout=30) as resposta:
                d = json.load(resposta)
            break
        except OSError:
            if tentativa == 3:
                raise
            time.sleep(5 * (tentativa + 1))
    # a categoria de cada lance é do ponto de vista de quem responde a ele
    return {"categoria": d["category"], "lances": {m["uci"]: m["category"] for m in d["moves"]}}


def posicoes(passo):
    """As posições a consultar. `tabela_depois`: a que sobra depois de cada resposta com captura."""
    if passo.texto("criterio") != "tabela_depois":
        return [passo.t.fen()]
    fens = []
    for lance in passo.aceitos:
        t = passo.t.copy()
        t.push(lance)
        for captura in list(t.generate_legal_captures()):
            t.push(captura)
            fens.append(t.fen())
            t.pop()
    return fens


def main():
    salvos = json.loads(DESTINO.read_text(encoding="utf-8")) if DESTINO.exists() else {}
    usados = {}
    for n, licao in licoes.todas():
        for passo in licoes.montar(n, licao):
            if not passo.texto("criterio").startswith("tabela"):
                continue
            for fen in posicoes(passo):
                usados[fen] = salvos.get(fen) or consultar(fen)
                d = usados[fen]
                bons = sorted(u for u, c in d["lances"].items() if c == {"win": "loss", "draw": "draw"}[d["categoria"]])
                print(f"{licao['id']}: {d['categoria']}, mantêm: {bons}, lição: {[j.uci() for j in passo.aceitos]}")
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    DESTINO.write_text(json.dumps(usados, indent=1, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
