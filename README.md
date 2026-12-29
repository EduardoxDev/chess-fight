<div align="center">

# Chess Fight

Xadrez para Windows escrito em Python: tabuleiro em 2D ou em perspectiva, adversário próprio, lições no tabuleiro,
partidas online por código, desafios de mate e temas configuráveis

[![Testes](https://github.com/EduardoxDev/chess-fight/actions/workflows/testes.yml/badge.svg)](https://github.com/EduardoxDev/chess-fight/actions/workflows/testes.yml)
[![Versão](https://img.shields.io/github/v/release/EduardoxDev/chess-fight?label=vers%C3%A3o)](https://github.com/EduardoxDev/chess-fight/releases/latest)
[![Python](https://img.shields.io/badge/python-3.10%2B-3776ab)](https://www.python.org/)
[![Licença](https://img.shields.io/badge/licen%C3%A7a-GPL--3.0-blue)](LICENSE)

**[Baixar para Windows](https://github.com/EduardoxDev/chess-fight/releases/latest/download/ChessFight.exe)**

Português · [English](README.en.md)

![Menu principal com a partida da Ópera sendo jogada](docs/demo.gif)

</div>

## Sumário

- [Instalar](#instalar)
- [Recursos](#recursos)
- [Telas](#telas)
- [Controles](#controles)
- [Jogar online](#jogar-online)
- [Rodar pelo código](#rodar-pelo-código)
- [Arquitetura](#arquitetura)
- [O computador](#o-computador)
- [Contribuir](#contribuir)

## Instalar

Baixe o [`ChessFight.exe`](https://github.com/EduardoxDev/chess-fight/releases/latest/download/ChessFight.exe)
e abra. É um arquivo só, sem instalador.

> O executável não é assinado, então o Windows pode exibir o aviso do SmartScreen. Para abrir, clique em
> **Mais informações** e depois em **Executar assim mesmo**.

## Recursos

| | |
|---|---|
| **Modos** | Contra o computador em 5 níveis, ou duas pessoas no mesmo computador |
| **Online** | Sala com código para jogar com um amigo em outra casa, sem conta |
| **Variantes** | Clássico e Xadrez960 |
| **Regras** | Roque, en passant, promoção, afogamento, repetição, 50 lances e material insuficiente |
| **Relógio** | De 1 a 30 minutos, com ou sem acréscimo |
| **Análise** | Dica, desfazer, revisão de lances e barra de vantagem |
| **Competir** | Seis ranks, ranqueada e normal, contra o computador ou outra pessoa no mesmo computador |
| **Aprender** | 48 lições em 5 níveis, do movimento das peças a partidas clássicas, com progresso salvo |
| **Novidades** | O que mudou em cada versão, dentro do jogo |
| **Desafios** | 12 mates em 1 e 12 mates em 2, cada um com solução única verificada por teste |
| **Partidas** | 3 clássicas para assistir, histórico das suas e exportação em PGN |
| **Visual** | 12 tabuleiros, 11 molduras, 10 estilos de peça, 7 fundos e 8 conjuntos prontos |

## Jogar online

No menu, **Jogar online**: um cria a sala e dita o código, o outro digita. Quem cai ou fecha o jogo tem 3 minutos
para voltar. Não há conta, senha nem bate-papo, e a partida não mexe no rank. Se ninguém fizer o primeiro lance em 5 minutos, a partida é
cancelada, sem vencedor.

A internet só é usada nessa tela. O servidor guarda o nome digitado e a partida enquanto a sala existe, tudo na
memória; o endereço de quem conecta serve só para os limites de abuso e é esquecido em até 10 minutos depois.

O endereço do servidor fica em [`recursos/servidor.json`](recursos/servidor.json). Vazio, o jogo avisa que o online
ainda não está disponível. Como pôr um servidor no ar: [servidor/README.md](servidor/README.md).

## Telas

| Partida | Perspectiva |
|---|---|
| ![Partida com relógio e barra de vantagem](docs/partida.png) | ![Tabuleiro em perspectiva](docs/perspectiva.png) |
| **Configurações** | **Desafios** |
| ![Conjuntos de tema nas configurações](docs/configuracoes.png) | ![Lista de desafios de mate](docs/desafios.png) |

## Controles

| Tecla ou mouse | Ação |
|---|---|
| Clique ou arraste | Mover uma peça |
| Botão direito | Desenhar setas e círculos |
| Setas ou roda do mouse | Rever lances |
| `H` | Dica |
| `Z` | Desfazer |
| `M` | Desligar e ligar o som |
| `F` | Virar o tabuleiro |
| `F11` | Tela cheia |
| `Esc` | Voltar |

No Xadrez960, para rocar, selecione o rei e clique na torre.

## Rodar pelo código

Requer Python 3.10 ou mais novo.

```bash
git clone https://github.com/EduardoxDev/chess-fight.git
cd chess-fight
python -m venv .venv
.venv\Scripts\activate        # Linux e macOS: source .venv/bin/activate
pip install -r requirements.txt
python ChessFight.py
```

O desenvolvimento é feito no Windows. Os testes também rodam no Linux, onde o texto usa a fonte padrão do pygame.

### Comandos de desenvolvimento

| Comando | O que faz |
|---|---|
| `pip install -r requirements-dev.txt` | Instala as ferramentas |
| `ruff check .` e `ruff format .` | Estilo do código |
| `python -m pytest` | Testes, sem abrir janela |
| `python ferramentas/fotos.py` | Refaz as capturas deste README |
| `python ferramentas/changelog.py` | Gera o CHANGELOG.md a partir de `recursos/novidades.json` |
| `python ferramentas/tabela_finais.py` | Confere os finais das lições no banco de finais do Lichess |
| `python ferramentas/fotos_novidades.py` | Refaz as imagens da tela Novidades |
| `python ferramentas/animacao.py` | Refaz a animação (precisa do ffmpeg) |
| `gerar_exe.bat` | Gera `dist\ChessFight.exe` |

## Arquitetura

As regras da partida não dependem da interface, e as telas não conhecem a geometria do tabuleiro: isso permite
trocar entre 2D e perspectiva sem mudar o jogo.

```mermaid
flowchart LR
    app[app.py<br>janela e telas] --> telas[telas/]
    telas --> partida[partida.py<br>jogadas e relógio]
    telas --> visao[visao.py<br>2D e perspectiva]
    telas --> motor[motor.py<br>computador]
    visao --> arte[arte.py<br>materiais e peças]
    arte --> temas[temas.py<br>catálogo]
    partida --> ajustes[ajustes.py<br>arquivos]
    partida --> chess[(python-chess)]
    motor --> chess
```

```
chessfight/     o jogo
recursos/       peças em SVG, desafios, lições e novidades
servidor/       servidor das partidas online
tests/          testes automáticos
ferramentas/    geradores de desafios, capturas e animação
docs/           imagens
```

Ajustes, placar, rank, progresso das lições e partida em andamento ficam em `%APPDATA%\ChessFight`.

Ao enviar uma tag `v*`, o GitHub Actions roda os testes, gera o executável e publica a release.

## O computador

O adversário é próprio, escrito em Python: minimax com poda alfa-beta, aprofundamento iterativo, extensão de
capturas e tabelas de posição simples. Atende iniciantes e intermediários e não se compara a motores como o
Stockfish.

## Contribuir

Veja [CONTRIBUTING.md](CONTRIBUTING.md). Problemas e ideias vão nas [issues](https://github.com/EduardoxDev/chess-fight/issues),
e as mudanças de cada versão estão no [CHANGELOG](CHANGELOG.md).

## Licença

[GPL-3.0-or-later](LICENSE). Os autores das peças e das bibliotecas estão em [CREDITOS.md](CREDITOS.md).
