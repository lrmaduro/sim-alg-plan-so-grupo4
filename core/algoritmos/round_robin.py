"""Round Robin (RR): cada proceso usa la CPU hasta `quantum` unidades y vuelve al final de la cola.

Estructura sugerida para la cola de listos: collections.deque.
"""

from core.algoritmos.base import Algoritmo
from core.proceso import Proceso
from core.scheduler import ResultadoSimulacion


class RoundRobin(Algoritmo):
    nombre = "Round Robin"

    def __init__(self, quantum: int = 4) -> None:
        if quantum <= 0:
            raise ValueError("El quantum debe ser mayor que 0.")
        self.quantum = quantum

    def planificar(self, procesos: list[Proceso]) -> ResultadoSimulacion:
        raise NotImplementedError("Pendiente: módulo de kernel (Marcello Fasano)")
