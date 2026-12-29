# Mudanças

Gerado de `recursos/novidades.json` por `ferramentas/changelog.py`. Edite o JSON, não este arquivo.

## 1.1.0 (29/12/2026)

Agora dá para jogar pela internet, cada um na sua casa: um cria a sala, o outro digita o código.

### Novo

- Jogar online, no menu: criar uma sala ou entrar com o código de um amigo.
- Quem cria escolhe o relógio, a cor (ou sorteio) e xadrez clássico ou Xadrez960.
- Durante a partida dá para desistir, propor empate e pedir revanche, com as cores trocadas.
- Aviso na tela quando o outro cai ou volta. Quem não volta em 3 minutos perde por abandono; o relógio continua correndo.
- Se ninguém fizer o primeiro lance em 5 minutos, a partida é cancelada, sem vencedor.
- A partida online entra no histórico e pode ser revista e salva em PGN. Ela não mexe no seu rank nem no placar.
- Online não tem dica, desfazer nem barra de vantagem, e não há bate-papo.
- A internet só é usada quando você abre Jogar online. O resto do jogo continua funcionando sem ela.

## 1.0.1 (29/12/2026)

Chegaram a área Aprender, com 48 lições no tabuleiro, e o modo Competir, com rank. Também há consertos de travamento e de regras de empate.

### Novo

- Área Aprender com cinco níveis: Primeiros passos (14 lições), Iniciante (10), Intermediário (8), Avançado (8) e Mestre e grande mestre (8).
- Modo Competir com seis ranks: Peão, Cavalo, Bispo, Torre, Dama e Rei.
- Ranqueada: vale pontos de rank, contra o computador com força parecida com a sua ou contra outra pessoa no mesmo computador. Sem dica e sem desfazer.
- Normal: o adversário é escolhido pelo seu rate, e o rank não muda. Os pontos valem só neste computador; não há partida pela internet.
- Página Novidades, esta aqui, com o que mudou em cada versão.
- Opção "Avisar peça em perigo", em Configurações, aba Jogo.
- Desligar e ligar o som sem sair da partida, no alto do painel ou com a tecla M.
- O número da versão aparece no menu, no título da janela e nas propriedades do arquivo ChessFight.exe.

### Melhorado

- O empate agora diz o motivo certo: posição repetida ou 50 lances, cada um com o seu texto.
- No Xadrez960 o roque também funciona clicando na casa onde o rei vai parar, e essa casa fica marcada.
- A janela não encolhe além de um tamanho em que tudo ainda dá para ler.
- Quando você desfaz um lance ou sai da partida, o computador para de calcular a resposta que não serve mais.

### Corrigido

- Rever uma partida de Xadrez960 que tinha roque fechava o jogo.
- O empate por repetição ou por 50 lances era declarado um lance antes da hora, e podia tirar de você um xeque-mate.
- Se o tempo acabasse com a escolha da promoção aberta, ainda dava para fazer o lance.
- A tecla Z desfazia o lance depois do xeque-mate, e o placar ficava errado.
- Ao mudar a largura da janela, o tabuleiro podia ficar desalinhado das peças.
- A tecla Esc, com a escolha da promoção aberta, saía da partida em vez de cancelar.
- Rever lances com a escolha da promoção aberta deixava as quatro peças presas na tela.
- A tecla H, na vez do computador, pedia uma dica no lugar da resposta dele.
- Fechar o jogo estando nas Configurações perdia o tempo do relógio desde o último lance.
- O botão Restaurar o padrão, nas Configurações, apagava os desafios já resolvidos.
- Com nome comprido e muitas capturas, as peças capturadas cobriam o relógio.

## 1.0.0 (28/12/2026)

Primeira versão pública do Chess Fight.

### Novo

- Partidas contra o computador em 5 níveis, ou duas pessoas no mesmo computador.
- Xadrez clássico e Xadrez960, com ou sem relógio.
- Tabuleiro visto de cima ou em perspectiva.
- 24 desafios de mate em 1 e em 2.
- 3 partidas clássicas para assistir, histórico das suas partidas e exportação em PGN.
- Dica, desfazer, revisão de lances e barra de vantagem.
- 12 tabuleiros, 11 molduras, 10 estilos de peça, 7 fundos e 8 conjuntos prontos.

## Protótipos (28/12/2026)

Antes da 1.0.0 não havia número de versão. Estas linhas vêm dos arquivos antigos guardados na pasta do jogo (main.py, jogo_v1.py, jogo.py e arte.py), todos do mesmo dia.

### Novo

- Começou como perguntas no terminal: quem joga de brancas e quem joga de pretas, ainda sem tabuleiro.
- Primeira janela com tabuleiro: partida contra o computador ou a dois, promoção, desfazer e tema claro ou escuro conforme o Windows.
- Depois veio o tabuleiro de madeira, as peças com sombra e os sons feitos pelo próprio jogo.
