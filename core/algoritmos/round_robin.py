"""Round Robin (RR): cada proceso usa la CPU hasta `quantum` unidades y vuelve al final de la cola.

Estructura sugerida para la cola de listos: collections.deque.
"""

from collections import deque

from core.algoritmos.base import Algoritmo
from core.proceso import Proceso
from core.scheduler import ResultadoSimulacion, Simulacion


class RoundRobin(Algoritmo):
    nombre = "Round Robin"

    def __init__(self, quantum: int = 4) -> None:
        if quantum <= 0:
            raise ValueError("El quantum debe ser mayor que 0.")
        self.quantum = quantum

    def planificar(self, procesos: list[Proceso]) -> ResultadoSimulacion:
        sim = Simulacion(procesos)
        cola_listos: deque[Proceso] = deque()

        while sim.hay_llegadas_pendientes or cola_listos:
            cola_listos.extend(sim.admitir_llegadas())

            if not cola_listos:
                sim.esperar_hasta(sim.proxima_llegada)
                continue

            proceso = cola_listos.popleft()
            sim.despachar(proceso)
            sim.ejecutar(proceso, self.quantum)

            # Los que llegaron durante el quantum esperan antes que el
            # proceso desalojado al final de ese quantum
            cola_listos.extend(sim.admitir_llegadas())
            if not proceso.terminado:
                sim.desalojar(proceso)
                cola_listos.append(proceso)

        return sim.resultado(self.nombre)
