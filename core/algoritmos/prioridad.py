"""Planificación por Prioridades (menor número = mayor prioridad), con o sin desalojo.

Estructura sugerida para la cola de listos: heapq con tuplas (prioridad, llegada, id).
"""

from core.algoritmos.base import Algoritmo
from core.proceso import Proceso
from core.scheduler import ResultadoSimulacion


class Prioridad(Algoritmo):
    nombre = "Prioridades"

    def __init__(self, desalojo: bool = False) -> None:
        self.desalojo = desalojo

    def planificar(self, procesos: list[Proceso]) -> ResultadoSimulacion:
        raise NotImplementedError("Pendiente: módulo de kernel (Marcello Fasano)")
