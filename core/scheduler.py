"""Motor de planificación: ejecuta algoritmos sobre copias limpias de procesos."""

from copy import deepcopy
from dataclasses import dataclass, field

from core.proceso import Proceso


@dataclass
class Tramo:
    """Intervalo del diagrama de Gantt: el proceso `id` usó la CPU en [inicio, fin).

    `id` es None cuando la CPU permaneció ociosa en ese intervalo.
    """

    id: str | None
    inicio: int
    fin: int


@dataclass
class ResultadoSimulacion:
    """Salida de una corrida: procesos terminados y su diagrama de Gantt."""

    algoritmo: str
    procesos: list[Proceso]
    gantt: list[Tramo] = field(default_factory=list)


def simular(algoritmo, procesos: list[Proceso]) -> ResultadoSimulacion:
    """Ejecuta `algoritmo` sobre una copia profunda de `procesos`.

    No modifica la lista ni los objetos `Proceso` originales.
    """
    copia = deepcopy(procesos)
    return algoritmo.planificar(copia)
