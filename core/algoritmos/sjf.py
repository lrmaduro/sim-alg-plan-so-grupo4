"""Shortest Job First (SJF) no apropiativo: al liberarse la CPU elige la menor ráfaga.

Estructura sugerida para la cola de listos: heapq con tuplas (rafaga, llegada, id)
para desempate determinista.
"""

from core.algoritmos.base import Algoritmo
from core.proceso import Proceso
from core.scheduler import ResultadoSimulacion


class SJF(Algoritmo):
    nombre = "SJF"

    def planificar(self, procesos: list[Proceso]) -> ResultadoSimulacion:
        raise NotImplementedError("Pendiente: módulo de kernel (Marcello Fasano)")
