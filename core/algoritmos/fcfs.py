"""First Come, First Served (FCFS): atiende procesos en orden de llegada (no apropiativo).

Estructura sugerida para la cola de listos: collections.deque.
"""

from core.algoritmos.base import Algoritmo
from core.proceso import Proceso
from core.scheduler import ResultadoSimulacion


class FCFS(Algoritmo):
    nombre = "FCFS"

    def planificar(self, procesos: list[Proceso]) -> ResultadoSimulacion:
        raise NotImplementedError("Pendiente: módulo de kernel (Marcello Fasano)")
