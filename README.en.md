<div align="center">

# Chess Fight

A chess game for Windows written in Python, with a 2D or perspective board, its own computer opponent,
mate puzzles and configurable themes

**[Download for Windows](https://github.com/EduardoxDev/chess-fight/releases/latest/download/ChessFight.exe)**

[Português](README.md) · English

![Main menu replaying the Opera Game](docs/demo.gif)

</div>

> The game interface is in Portuguese.

## Features

- Play against the computer on 5 levels, or two players on the same machine
- Classic chess and Chess960, with the full rules
- Clocks from 1 to 30 minutes, with or without increment
- Hints, takeback, move review and an evaluation bar
- 24 mate puzzles (mate in 1 and mate in 2), each with a single solution checked by the tests
- 3 classic games to watch, your own game history and PGN export
- 12 boards, 11 frames, 10 piece styles, 7 backgrounds and 8 ready-made themes

## Run from source

Requires Python 3.10 or newer.

```bash
git clone https://github.com/EduardoxDev/chess-fight.git
cd chess-fight
python -m venv .venv
.venv\Scripts\activate        # Linux and macOS: source .venv/bin/activate
pip install -r requirements.txt
python ChessFight.py
```

## Development

```bash
pip install -r requirements-dev.txt
ruff check . && ruff format --check .
python -m pytest
```

Code identifiers are in Portuguese. Game state lives in `chessfight/partida.py`, board rendering in
`visao.py` and `arte.py`, and each screen has its own file in `chessfight/telas/`.

## License

[GPL-3.0-or-later](LICENSE). Piece set and library authors are listed in [CREDITOS.md](CREDITOS.md).
