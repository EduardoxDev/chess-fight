"""Preferências, placar e partida salva, guardados em %APPDATA%\\ChessFight."""

import json
import os
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path


def pasta_de_dados():
    base = os.environ.get("CHESSFIGHT_DADOS") or Path(os.environ.get("APPDATA", Path.home())) / "ChessFight"
    Path(base).mkdir(parents=True, exist_ok=True)
    return Path(base)


def ler(nome, padrao):
    try:
        return json.loads((pasta_de_dados() / nome).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return padrao


def gravar(nome, dados):
    destino = pasta_de_dados() / nome
    temporario = destino.with_suffix(".tmp")
    temporario.write_text(json.dumps(dados, ensure_ascii=False, indent=1), encoding="utf-8")
    temporario.replace(destino)


@dataclass
class Ajustes:
    tabuleiro: int = 0
    moldura: int = 0
    pecas: int = 0
    fundo: str = "automatico"
    coordenadas: bool = True
    mostrar_jogadas: bool = True
    avisar_perigo: bool = False
    destacar_ultimo: bool = True
    animacao: int = 2  # 0 desligada, 1 rápida, 2 normal, 3 lenta
    dama_automatica: bool = False
    virar_a_dois: bool = False
    confirmar_desistencia: bool = True
    volume: int = 2  # 0 a 3
    batida: int = 0
    tela_cheia: bool = False
    visao: int = 0  # 0 de cima, 1 em perspectiva
    barra_vantagem: bool = False
    transicoes: bool = True
    # última escolha na tela de nova partida
    contra_computador: bool = True
    nivel: int = 2
    cor: int = 0  # 0 brancas, 1 pretas, 2 sorteio
    relogio: int = 0
    nome_brancas: str = ""
    nome_pretas: str = ""
    nome_perfil: str = ""  # perfil usado nas partidas que valem pontos
    variante: int = 0  # 0 clássico, 1 Xadrez960
    # última escolha em "Jogar online"
    nome_online: str = ""
    online_relogio: int = 4
    online_cor: int = 2  # 0 brancas, 1 pretas, 2 sorteio
    online_variante: int = 0
    versao_vista: str = ""  # última versão cujas novidades a pessoa abriu
    resolvidos: list = field(default_factory=list)  # desafios já feitos
    placar: dict = field(default_factory=dict)  # nível -> [vitórias, derrotas, empates]

    @classmethod
    def carregar(cls):
        salvos = ler("ajustes.json", {})
        padrao = cls()
        validos = {
            f.name: salvos[f.name]
            for f in fields(cls)
            if f.name in salvos and type(salvos[f.name]) is type(getattr(padrao, f.name))
        }
        a = cls(**validos)
        a.online_relogio %= 7  # arquivo editado à mão não pode derrubar o jogo
        a.online_cor %= 3
        a.online_variante %= 2
        return a

    def salvar(self):
        gravar("ajustes.json", asdict(self))
