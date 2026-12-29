"""O que a 1.0.1 trouxe de novo, usado pela tela como um jogador faria."""

import re
from pathlib import Path

import chess
import pygame
import pytest

from chessfight import __version__, ajustes, licoes, novidades
from chessfight.arte import RECURSOS
from chessfight.partida import Partida, em_perigo
from chessfight.telas.aprender import Aprender, Licao

RAIZ = Path(__file__).resolve().parent.parent


def tecla(mesa, key):
    mesa.tela.evento(pygame.event.Event(pygame.KEYDOWN, key=key))


def lance(mesa, jogada):
    mesa.lance(chess.square_name(jogada.from_square), chess.square_name(jogada.to_square))
    if mesa.tela.promovendo:
        area = next(r for r, tipo in mesa.tela.opcoes_promocao if tipo == jogada.promotion)
        mesa.tela.evento(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=area.center))
        mesa.tela.animacao = None
        mesa.desenhar()


def esperar_resposta(mesa):
    limite = pygame.time.get_ticks() + 3000
    while mesa.tela.responder_em and pygame.time.get_ticks() < limite:
        mesa.tela.atualizar(20)
        pygame.time.wait(20)
    mesa.tela.animacao = None
    mesa.desenhar()


def test_todas_as_licoes_podem_ser_concluidas_clicando(mesa):
    """Joga a trilha inteira pela tela, com cliques nas casas."""
    mesa.app.ajustes.animacao = 0
    mesa.app.ir("licao", ident="tabuleiro")
    total = sum(len(n["licoes"]) for n in licoes.niveis())
    feitas = 0
    while isinstance(mesa.tela, Licao):
        tela, ident, indice = mesa.tela, mesa.tela.licao["id"], mesa.tela.indice
        mesa.desenhar()
        if tela.estado == "joga":
            lance(mesa, tela.passo.aceitos[0])
            assert tela.estado == "certo", f"{ident} passo {indice + 1}: {tela.mensagem}"
            esperar_resposta(mesa)
        feitas += indice == len(tela.passos) - 1
        tecla(mesa, pygame.K_RETURN)
    assert feitas == total == len(licoes.progresso()["concluidas"])


def test_passos_de_continuacao_so_vem_depois_de_um_unico_lance():
    """A posição seguinte é calculada com o primeiro lance aceito: não pode haver outro possível."""
    for nivel, licao in licoes.todas():
        passos = licoes.montar(nivel, licao)
        for antes, depois in zip(passos, passos[1:], strict=False):
            if not any(chave in depois.dados for chave in ("fen", "de", "partida")) and antes.aceitos:
                assert len(antes.aceitos) == 1, licao["id"]


def test_lance_errado_explica_e_deixa_tentar_de_novo(mesa):
    mesa.app.ir("licao", ident="torre")
    mesa.lance("a1", "a4")
    assert mesa.tela.estado == "errado" and "casa" in mesa.tela.mensagem
    tecla(mesa, pygame.K_RETURN)
    assert mesa.tela.estado == "joga" and mesa.tela.t.piece_at(chess.A1)
    mesa.lance("a1", "c3")  # a torre não anda na diagonal
    assert "não pode ir" in mesa.tela.mensagem


def test_dica_resposta_e_passo_anterior(mesa):
    mesa.app.ir("licao", ident="torre")
    mesa.tela.pedir_dica()
    mesa.tela.mostrar_resposta()
    mesa.desenhar()
    assert mesa.tela.mostrando in mesa.tela.passo.aceitos
    mesa.lance("a1", "a6")
    mesa.tela.continuar()
    assert mesa.tela.indice == 1
    mesa.tela.anterior()
    assert mesa.tela.indice == 0


def test_progresso_continua_no_passo_em_que_parou(mesa):
    mesa.app.ir("licao", ident="torre")
    mesa.lance("a1", "a6")
    mesa.tela.continuar()
    mesa.app.ir("aprender")
    assert mesa.tela.proxima == "torre"
    tecla(mesa, pygame.K_RETURN)
    assert mesa.tela.licao["id"] == "torre" and mesa.tela.indice == 1


def test_rever_licao_feita_nao_apaga_o_progresso(mesa):
    licoes.anotar("torre", concluida=True)
    mesa.app.ir("licao", ident="torre")
    assert "torre" in licoes.progresso()["concluidas"]


def test_trilha_abre_cada_nivel_e_a_licao_clicada(mesa):
    mesa.app.ir("aprender")
    assert isinstance(mesa.tela, Aprender)
    for nivel in range(len(licoes.niveis())):
        mesa.tela.nivel = nivel
        mesa.desenhar()


def test_quem_ja_jogava_continua_com_os_seus_dados(mesa):
    """Arquivos gravados pela 1.0.0, sem os campos novos, abrem iguais."""
    ajustes.gravar("ajustes.json", {"tabuleiro": 4, "volume": 1, "placar": {"2": [1, 0, 0]}, "nivel": 3})
    a = ajustes.Ajustes.carregar()
    assert (a.tabuleiro, a.volume, a.nivel, a.placar) == (4, 1, 3, {"2": [1, 0, 0]})
    assert a.avisar_perigo is False and a.versao_vista == ""


def test_versao_e_a_mesma_em_todo_lugar():
    projeto = re.search(r'^version = "(.+)"$', (RAIZ / "pyproject.toml").read_text(encoding="utf-8"), re.M)
    assert __version__ == projeto[1] == novidades.versoes()[0]["versao"] == "1.1.0"
    assert f"'{__version__}'" in (RAIZ / "versao_exe.txt").read_text(encoding="utf-8")


def test_changelog_md_esta_em_dia():
    assert (RAIZ / "CHANGELOG.md").read_text(encoding="utf-8") == novidades.markdown()


def test_numeros_das_novidades_batem_com_a_trilha():
    texto = next(v for v in novidades.versoes() if v["versao"] == "1.0.1")["novo"][0]
    for nivel in licoes.niveis():
        assert f"{nivel['nivel']} ({len(nivel['licoes'])}" in texto


def test_novidades_abre_cada_versao_rola_e_os_botoes_levam_a_novidade(mesa):
    for versao in novidades.versoes():
        for destaque in versao.get("destaques", []):
            assert (RECURSOS / "novidades" / destaque["imagem"]).exists()
    mesa.app.ir("novidades")
    mesa.desenhar()
    tela = mesa.tela
    for i in range(len(tela.versoes)):
        tela.escolher(i)
        mesa.desenhar()
    tela.escolher([v["versao"] for v in tela.versoes].index("1.0.1"))
    mesa.desenhar()
    tecla(mesa, pygame.K_END)
    mesa.desenhar()
    assert tela.rolagem > 0 and mesa.app.ajustes.versao_vista == __version__
    tecla(mesa, pygame.K_HOME)
    mesa.desenhar()
    area, _ = next((r, a) for r, a in tela.areas if r.w > 300)  # a primeira foto
    tela.evento(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=area.center))
    assert isinstance(mesa.tela, Aprender)


@pytest.mark.parametrize(
    "fen, casas",
    [
        ("4k3/8/8/8/4p3/5N2/8/4K3 w - - 0 1", [chess.F3]),  # atacado por um peão
        ("4k3/8/8/3r4/8/8/8/3RK3 w - - 0 1", []),  # torre contra torre defendida: troca justa
        ("4k3/8/8/3r4/8/8/8/3R2K1 w - - 0 1", [chess.D1]),  # sem defesa
        (chess.STARTING_FEN, []),
    ],
)
def test_aviso_de_peca_em_perigo(fen, casas):
    assert em_perigo(chess.Board(fen)) == casas


def test_som_desliga_e_volta_no_mesmo_volume(mesa):
    mesa.app.ajustes.volume = 3
    mesa.app.jogar(Partida(contra_computador=False))
    tecla(mesa, pygame.K_m)
    assert mesa.app.ajustes.volume == 0
    mesa.desenhar()
    tecla(mesa, pygame.K_m)
    assert mesa.app.ajustes.volume == 3


def test_destaque_da_1_1_0_leva_ao_jogar_online(mesa):
    mesa.app.ir("novidades")
    mesa.desenhar()
    area, _ = next((r, a) for r, a in mesa.tela.areas if r.w > 300)
    mesa.tela.evento(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=area.center))
    assert type(mesa.tela).__name__ == "Online"
