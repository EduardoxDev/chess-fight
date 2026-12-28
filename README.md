# Chess Fight

Xadrez para Windows escrito em Python com pygame-ce: tabuleiro em 2D ou em perspectiva, adversário
próprio, desafios de mate e temas configuráveis.

![Menu principal](docs/menu.png)

## Baixar e jogar

Baixe o `ChessFight.exe` na página de [releases](../../releases) e abra. Não precisa instalar nada.

> O Windows pode avisar que o programa é de um autor desconhecido, porque o executável não é assinado.

## O que tem

- Partidas contra o computador, em 5 níveis, ou entre duas pessoas no mesmo computador
- Xadrez clássico ou Xadrez960, com roque, en passant, promoção, afogamento e empates
- Relógio de 1 a 30 minutos, com ou sem acréscimo
- Dica, desfazer, revisão de lances e barra de vantagem
- 24 desafios de mate em 1 e em 2
- 3 partidas clássicas para assistir e o histórico das suas, com exportação em PGN
- 12 tabuleiros, 11 molduras, 10 estilos de peça, 7 fundos e 8 conjuntos prontos

| Partida | Perspectiva |
|---|---|
| ![Partida](docs/partida.png) | ![Perspectiva](docs/perspectiva.png) |

| Configurações | Desafios |
|---|---|
| ![Configurações](docs/configuracoes.png) | ![Desafios](docs/desafios.png) |

## Controles

| Tecla ou mouse | Ação |
|---|---|
| Clique ou arraste | mover uma peça |
| Botão direito | desenhar setas e círculos |
| Setas, roda do mouse | rever lances |
| `H` | dica |
| `Z` | desfazer |
| `F` | virar o tabuleiro |
| `F11` | tela cheia |
| `Esc` | voltar |

No Xadrez960, para rocar, selecione o rei e clique na torre.

## Rodar pelo código

Precisa de Python 3.10 ou mais novo.

```bash
python -m venv .venv
.venv\Scripts\activate        # no Linux e no macOS: source .venv/bin/activate
pip install -r requirements.txt
python ChessFight.py
```

O jogo é desenvolvido no Windows. Em outros sistemas as letras usam a fonte padrão do pygame.

## Desenvolver

```bash
pip install -r requirements-dev.txt
ruff check .                      # estilo
python -m pytest                  # testes, sem abrir janela
python ferramentas/fotos.py       # refaz as imagens deste README
gerar_exe.bat                     # gera dist\ChessFight.exe
```

### Como o código está organizado

```
chessfight/
  app.py          janela e troca de telas
  partida.py      jogadas, relógio, resultado e arquivos
  motor.py        o computador (minimax com poda alfa-beta)
  problemas.py    verificação de mates forçados
  visao.py        tabuleiro plano e em perspectiva
  arte.py         materiais, peças e sombras
  temas.py        catálogo de cores, molduras e níveis
  ajustes.py      preferências salvas
  telas/          uma tela por arquivo
recursos/         peças em SVG e desafios
tests/            testes automáticos
ferramentas/      gerador de desafios e de capturas
```

Seus ajustes, placar e partida em andamento ficam em `%APPDATA%\ChessFight`.

## O computador

É um adversário próprio, escrito em Python: busca minimax com poda alfa-beta, extensão de capturas e
tabelas de posição simples. Serve bem para iniciantes e intermediários. Não se compara a motores como o Stockfish.

## Licença

[GPL-3.0-or-later](LICENSE). Autores das peças e das bibliotecas em [CREDITOS.md](CREDITOS.md).
