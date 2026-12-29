"""Gera o CHANGELOG.md a partir de `recursos/novidades.json`: python ferramentas/changelog.py"""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

from chessfight import novidades

(RAIZ / "CHANGELOG.md").write_text(novidades.markdown(), encoding="utf-8", newline="\n")
print("CHANGELOG.md atualizado")
