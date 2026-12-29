"""O histórico de versões, lido de `recursos/novidades.json`. Também gera o CHANGELOG.md."""

import datetime
import json

from .arte import RECURSOS

SECOES = (("novo", "Novo"), ("melhorado", "Melhorado"), ("corrigido", "Corrigido"))


def versoes():
    return json.loads((RECURSOS / "novidades.json").read_text(encoding="utf-8"))["versoes"]


def data(versao):
    return datetime.date.fromisoformat(versao["data"]).strftime("%d/%m/%Y")


def markdown():
    linhas = [
        "# Mudanças",
        "",
        "Gerado de `recursos/novidades.json` por `ferramentas/changelog.py`. Edite o JSON, não este arquivo.",
    ]
    for v in versoes():
        linhas += ["", f"## {v['versao']} ({data(v)})", "", v["resumo"]]
        for chave, nome in SECOES:
            if v.get(chave):
                linhas += ["", f"### {nome}", ""] + [f"- {item}" for item in v[chave]]
    return "\n".join(linhas) + "\n"
