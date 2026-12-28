"""Catálogo de tudo o que o jogador pode escolher."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Tabuleiro:
    nome: str
    material: str  # madeira, marmore ou liso
    clara: tuple
    escura: tuple


@dataclass(frozen=True)
class Moldura:
    nome: str
    material: str  # madeira, marmore, metal, couro ou nenhuma
    cor: tuple
    filete: tuple
    letras: tuple
    largura: float = 0.34  # em casas


@dataclass(frozen=True)
class Fundo:
    nome: str
    cor: tuple
    texto: tuple
    fraco: tuple
    linha: tuple
    material: str = "liso"


@dataclass(frozen=True)
class Pecas:
    nome: str
    pasta: str = ""  # vazio: desenho clássico, recolorido aqui
    brancas: tuple = ()  # (luz, meio, sombra, contorno)
    pretas: tuple = ()


TABULEIROS = [
    Tabuleiro("Bordo e nogueira", "madeira", (226, 197, 150), (133, 88, 55)),
    Tabuleiro("Cerejeira", "madeira", (232, 196, 160), (150, 76, 52)),
    Tabuleiro("Carvalho", "madeira", (214, 188, 140), (112, 90, 62)),
    Tabuleiro("Ébano e marfim", "madeira", (232, 222, 200), (66, 52, 44)),
    Tabuleiro("Mármore verde", "marmore", (226, 226, 214), (62, 106, 88)),
    Tabuleiro("Mármore cinza", "marmore", (222, 222, 220), (108, 112, 118)),
    Tabuleiro("Mármore rosso", "marmore", (232, 218, 204), (134, 62, 56)),
    Tabuleiro("Torneio", "liso", (235, 235, 208), (118, 150, 86)),
    Tabuleiro("Azul clássico", "liso", (222, 227, 230), (108, 142, 170)),
    Tabuleiro("Ardósia", "liso", (196, 200, 204), (92, 100, 112)),
    Tabuleiro("Nogueira real", "madeira", (206, 164, 112), (84, 48, 30)),
    Tabuleiro("Mármore azul", "marmore", (220, 224, 230), (50, 74, 118)),
]

MOLDURAS = [
    Moldura("Nogueira", "madeira", (66, 40, 25), (196, 158, 100), (214, 186, 140)),
    Moldura("Mogno", "madeira", (104, 40, 28), (208, 164, 104), (232, 198, 150)),
    Moldura("Ébano", "madeira", (32, 26, 24), (206, 168, 84), (206, 168, 84)),
    Moldura("Carvalho claro", "madeira", (176, 136, 88), (92, 62, 34), (58, 38, 20)),
    Moldura("Mármore negro", "marmore", (34, 34, 38), (198, 198, 204), (214, 214, 220)),
    Moldura("Mármore branco", "marmore", (222, 220, 214), (150, 126, 82), (86, 74, 56)),
    Moldura("Ouro velho", "metal", (168, 132, 66), (246, 218, 150), (48, 32, 10)),
    Moldura("Aço", "metal", (132, 138, 146), (224, 230, 238), (22, 26, 32)),
    Moldura("Couro", "couro", (92, 46, 30), (206, 170, 116), (224, 192, 146), 0.42),
    Moldura("Fina", "madeira", (52, 36, 26), (150, 120, 80), (0, 0, 0), 0.12),
    Moldura("Sem moldura", "nenhuma", (0, 0, 0), (0, 0, 0), (0, 0, 0), 0),
]

FUNDOS = {
    "automatico": None,
    "escuro": Fundo("Escuro", (24, 21, 19), (242, 235, 222), (150, 139, 125), (58, 51, 45)),
    "claro": Fundo("Claro", (241, 235, 224), (40, 32, 26), (122, 109, 94), (208, 196, 176)),
    "feltro": Fundo("Feltro verde", (30, 68, 50), (240, 236, 220), (156, 182, 164), (60, 100, 80), "feltro"),
    "noite": Fundo("Azul noite", (18, 26, 42), (232, 236, 244), (132, 146, 170), (46, 58, 82)),
    "vinho": Fundo("Vinho", (52, 20, 28), (246, 232, 226), (184, 142, 144), (90, 46, 54), "feltro"),
    "pedra": Fundo("Pedra", (70, 72, 76), (244, 244, 242), (176, 178, 182), (102, 105, 110), "marmore"),
}

PECAS = [
    Pecas(
        "Marfim e ébano",
        brancas=("#fffdf4", "#f4e7ca", "#c4a97c", "#3b2a1b"),
        pretas=("#77655a", "#342923", "#0e0a08", "#0e0a08"),
    ),
    Pecas(
        "Clássicas",
        brancas=("#ffffff", "#ffffff", "#ffffff", "#000000"),
        pretas=("#000000", "#000000", "#000000", "#000000"),
    ),
    Pecas(
        "Rubi e safira",
        brancas=("#ffd9d2", "#d8493a", "#8c1d18", "#3a0806"),
        pretas=("#9fc2ff", "#2c58b0", "#0e2458", "#061030"),
    ),
    Pecas(
        "Ouro e prata",
        brancas=("#fff3c0", "#e0b64a", "#8f6a18", "#3c2a06"),
        pretas=("#f4f7fb", "#a4adb9", "#565f6c", "#20252c"),
    ),
    Pecas("Merida", "merida"),
    Pecas("Chessnut", "chessnut"),
    Pecas("Fantasia", "fantasy"),
    Pecas("Espacial", "spatial"),
    Pecas("Celta", "celtic"),
    Pecas("MPChess", "mpchess"),
]

# (nome, profundidade máxima, segundos, erro aleatório em centipeões)
NIVEIS = [
    ("Iniciante", 1, 0.4, 220),
    ("Fácil", 2, 0.7, 90),
    ("Médio", 3, 1.2, 20),
    ("Difícil", 5, 2.5, 0),
    ("Máximo", 7, 6.0, 0),
]

# (nome, segundos iniciais, acréscimo por lance)
RELOGIOS = [
    ("Sem relógio", 0, 0),
    ("1 min", 60, 0),
    ("3 + 2", 180, 2),
    ("5 min", 300, 0),
    ("10 min", 600, 0),
    ("15 + 10", 900, 10),
    ("30 min", 1800, 0),
]

# (nome, tabuleiro, moldura, peças, fundo)
CONJUNTOS = [
    ("Clube", 0, 0, 0, "automatico"),
    ("Salão nobre", 10, 6, 0, "vinho"),
    ("Mármore", 5, 4, 1, "pedra"),
    ("Torneio", 7, 9, 5, "claro"),
    ("Mesa de feltro", 4, 1, 4, "feltro"),
    ("Meia-noite", 11, 7, 3, "noite"),
    ("Arena", 6, 2, 2, "escuro"),
    ("Biblioteca", 2, 8, 4, "escuro"),
]
