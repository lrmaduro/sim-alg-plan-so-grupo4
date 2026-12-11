"""Configuración de pytest: permite importar los paquetes desde la raíz del repo."""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
CASOS = RAIZ / "casos"
