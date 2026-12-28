# Como contribuir

1. Faça um fork e crie um ramo para a sua mudança.
2. Instale as dependências: `pip install -r requirements-dev.txt`
3. Antes de abrir o pull request: `ruff format .`, `ruff check .` e `python -m pytest`

Os nomes no código são em português. Regras da partida ficam em `partida.py`,
desenho em `visao.py` e `arte.py`, e cada tela em um arquivo de `telas/`.
