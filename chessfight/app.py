"""Janela, troca de telas e laço principal."""

import ctypes
import os
import sys
import warnings

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

import pygame

from . import __version__, arte, temas
from .ajustes import Ajustes
from .som import Som
from .telas.aprender import Aprender, Licao
from .telas.competir import Competir
from .telas.configuracoes import Configuracoes
from .telas.desafios import Desafio, Desafios
from .telas.inicio import Inicio
from .telas.jogo import Jogo
from .telas.nova import Nova
from .telas.novidades import Novidades
from .telas.online import Online
from .telas.partidas import Partidas

TELAS = {
    "inicio": Inicio,
    "nova": Nova,
    "configuracoes": Configuracoes,
    "desafios": Desafios,
    "desafio": Desafio,
    "partidas": Partidas,
    "aprender": Aprender,
    "licao": Licao,
    "novidades": Novidades,
    "competir": Competir,
    "online": Online,
}
TRANSICAO = 220  # ms
JANELA_MINIMA = (900, 600)


def _windows_em_modo_claro():
    try:
        import winreg

        chave = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
        )
        return bool(winreg.QueryValueEx(chave, "AppsUseLightTheme")[0])
    except (ImportError, OSError):
        return False


class App:
    def __init__(self):
        if sys.platform == "win32":
            try:
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except (AttributeError, OSError):
                pass
        pygame.mixer.pre_init(22050, -16, 1, 256)
        pygame.init()
        self.ajustes = Ajustes.carregar()
        self.som = Som(self.ajustes)
        self.claro = _windows_em_modo_claro()
        pygame.display.set_caption(f"Chess Fight {__version__}")
        pygame.display.set_icon(self.icone())
        self.abrir_janela()
        self.rodando = True
        self._papel = None, None
        self._anterior = None  # imagem da tela que está saindo
        self.proxima_classica = 0
        self.tela = Inicio(self)

    def abrir_janela(self):
        if self.ajustes.tela_cheia:
            self.janela = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
        else:
            largura, altura = pygame.display.get_desktop_sizes()[0]
            h = int(min(altura * 0.86, largura * 0.92 / 1.6))
            self.janela = pygame.display.set_mode((int(h * 1.6), h), pygame.RESIZABLE)
            with warnings.catch_warnings():  # o aviso é sobre uma troca futura da API de janela
                warnings.simplefilter("ignore", DeprecationWarning)
                pygame.Window.from_display_module().minimum_size = JANELA_MINIMA

    def icone(self):
        img = pygame.Surface((256, 256), pygame.SRCALPHA)
        pygame.draw.rect(img, temas.TABULEIROS[0].escura, img.get_rect(), border_radius=48)
        img.blit(arte.peca(0, "N", 232), (12, 12))
        return img

    def fundo_do_windows(self):
        return temas.FUNDOS["claro" if self.claro else "escuro"]

    def fundo(self):
        return temas.FUNDOS.get(self.ajustes.fundo) or self.fundo_do_windows()

    def papel(self, fundo, tamanho):
        """Fundo com textura, do tamanho da janela."""
        if self._papel[0] != (fundo, tamanho):
            tex = arte.textura(fundo.material, fundo.cor, 9)
            self._papel = (fundo, tamanho), pygame.transform.smoothscale(tex, tamanho)
        return self._papel[1]

    def mostrar(self, tela):
        if self.ajustes.transicoes:
            self._anterior = self.janela.copy(), pygame.time.get_ticks()
        self.tela = tela

    def ir(self, nome, **opcoes):
        self.mostrar(TELAS[nome](self, **opcoes))

    def jogar(self, partida):
        self.mostrar(Jogo(self, partida))

    def sair(self):
        self.rodando = False

    def quadro(self, superficie, mouse):
        self.tela.preparar(superficie, mouse)
        self.tela.desenhar()
        if self._anterior and superficie is self.janela:
            imagem, inicio = self._anterior
            passou = (pygame.time.get_ticks() - inicio) / TRANSICAO
            if passou >= 1 or imagem.get_size() != superficie.get_size():
                self._anterior = None
            else:
                imagem.set_alpha(int(255 * (1 - passou)))
                superficie.blit(imagem, (0, 0))

    def rodar(self):
        relogio = pygame.time.Clock()
        self.quadro(self.janela, (-1, -1))
        while self.rodando:
            ms = relogio.tick(60)
            for e in pygame.event.get():
                if e.type == pygame.QUIT:
                    self.sair()
                elif e.type == pygame.KEYDOWN and e.key == pygame.K_F11:
                    self.ajustes.tela_cheia = not self.ajustes.tela_cheia
                    self.abrir_janela()
                else:
                    self.tela.evento(e)
            self.tela.atualizar(ms)
            self.quadro(self.janela, pygame.mouse.get_pos())
            pygame.display.flip()
        self.encerrar()
        pygame.quit()

    def encerrar(self):
        """Guarda a partida em andamento (mesmo vista das configurações) e as preferências."""
        jogo = self.tela if isinstance(self.tela, Jogo) else getattr(self.tela, "voltar", None)
        if isinstance(jogo, Jogo):
            jogo.p.guardar()
        conexao = getattr(self.tela, "conexao", None)
        if conexao:  # fecha direito: o outro fica sabendo na hora e dá para voltar
            conexao.fechar(esperar=1)
        self.ajustes.salvar()
