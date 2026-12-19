"""Configuración de pytest: permite importar los paquetes desde la raíz del repo."""

import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
CASOS = RAIZ / "casos"

import pytest  # noqa: E402

from core.proceso import Proceso  # noqa: E402


def _crear(filas):
    return [Proceso(*fila) for fila in filas]


@pytest.fixture
def conjunto1():
    """Conjunto 1 del enunciado (sección 5.1)."""
    return _crear([("P1", 0, 8, 3), ("P2", 1, 4, 1),
                   ("P3", 2, 9, 4), ("P4", 3, 5, 2)])


@pytest.fixture
def conjunto2():
    """Conjunto 2 del enunciado (sección 5.1)."""
    return _crear([("P1", 0, 10, 2), ("P2", 2, 3, 1), ("P3", 4, 6, 3),
                   ("P4", 6, 1, 1), ("P5", 8, 4, 2)])


@pytest.fixture
def conjunto3():
    """Conjunto 3 propio del equipo (casos/conjunto3.csv)."""
    return _crear([("P1", 0, 5, 2), ("P2", 0, 3, 1), ("P3", 2, 7, 3),
                   ("P4", 17, 2, 1)])


@pytest.fixture
def conjunto_bordes():
    """Casos extremos: entrada desordenada, llegadas simultáneas, SJF no
    apropiativo, CPU ociosa (t=14..18) y empate total de llegada y ráfaga."""
    return _crear([("P1", 3, 4, 2), ("P2", 0, 6, 1), ("P3", 0, 2, 3),
                   ("P4", 18, 3, 1), ("P5", 18, 3, 4), ("P6", 5, 2, 2)])
