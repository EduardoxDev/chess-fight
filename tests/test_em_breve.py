"""Sem endereço de servidor, o online aparece como "Em breve" e nada tenta se conectar."""

import pygame
import pytest

from chessfight import ajustes, novidades
from chessfight.online import cliente
from chessfight.telas.base import Tela
from chessfight.telas.jogo_online import SESSAO


@pytest.fixture
def sem_servidor(monkeypatch):
    monkeypatch.setenv("CHESSFIGHT_SERVIDOR", "")

    def proibido(*a, **k):
        raise AssertionError("tentou se conectar")

    monkeypatch.setattr(cliente.Conexao, "start", proibido)
    monkeypatch.setattr(cliente, "connect", proibido)


def escritos(mesa, monkeypatch):
    """Todo texto que a tela atual desenha."""
    textos = []
    original = Tela.escrever

    def anotar(self, conteudo, *a, **k):
        textos.append(conteudo)
        return original(self, conteudo, *a, **k)

    monkeypatch.setattr(Tela, "escrever", anotar)
    mesa.desenhar()
    monkeypatch.setattr(Tela, "escrever", original)
    return textos


def teclar(mesa, tecla, mod=0):
    mesa.tela.evento(pygame.event.Event(pygame.KEYDOWN, key=tecla, mod=mod, unicode=""))


def test_menu_marca_o_online_como_em_breve(sem_servidor, mesa, monkeypatch):
    textos = escritos(mesa, monkeypatch)
    assert "Jogar online" in textos and "Em breve" in textos


def test_menu_sem_a_marca_quando_ha_servidor(monkeypatch, mesa):
    monkeypatch.setenv("CHESSFIGHT_SERVIDOR", "wss://exemplo.invalid")
    mesa.app.ir("inicio")
    assert "Em breve" not in escritos(mesa, monkeypatch)


def test_tela_em_breve_nao_oferece_sala_nem_volta_nem_erro(sem_servidor, mesa, monkeypatch):
    ajustes.gravar(SESSAO, {"url": "", "codigo": "K7A4CE", "chave": "x", "aberta": True})
    mesa.app.ir("online")
    textos = escritos(mesa, monkeypatch)
    assert "Em breve" in textos
    assert "Jogar com um amigo por código chega numa próxima versão." in " ".join(textos)
    for proibido in ("Criar sala", "Entrar com código", "Voltar a ela", "Seu nome"):
        assert proibido not in textos
    assert not mesa.tela.mensagem and not mesa.tela.sessao


def test_tela_em_breve_aguenta_teclado_e_cliques_sem_conectar(sem_servidor, mesa):
    mesa.app.ir("online")
    mesa.desenhar()
    for tecla in (pygame.K_RETURN, pygame.K_BACKSPACE):
        teclar(mesa, tecla)
    teclar(mesa, pygame.K_v, pygame.KMOD_CTRL)
    mesa.tela.evento(pygame.event.Event(pygame.TEXTINPUT, text="K7A4CE"))
    assert not mesa.tela.conexao and not mesa.tela.codigo
    botoes = [area for area, _ in mesa.tela.areas]
    assert len(botoes) == 2  # "Voltar" e "Voltar ao menu"
    mesa.tela.evento(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=botoes[-1].center))
    assert type(mesa.tela).__name__ == "Inicio"


def test_novidades_da_1_1_0_nao_prometem_partida_online():
    """A versão sai sem servidor: nada de destaque, foto ou atalho para o online."""
    versao = next(v for v in novidades.versoes() if v["versao"] == "1.1.0")
    assert not versao.get("destaques")
    assert "ainda não funciona" in versao["resumo"]
    assert not any(d.get("abrir") == "online" for v in novidades.versoes() for d in v.get("destaques", []))
