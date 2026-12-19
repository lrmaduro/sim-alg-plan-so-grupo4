"""First Come, First Served (FCFS): atiende procesos en orden de llegada (no apropiativo).

Teoría: el proceso que obtiene la CPU la conserva hasta completar su ráfaga.

Estructura de datos: cola de listos FIFO (collections.deque); se agrega por
el final y se despacha por el frente, ambas operaciones en O(1).

Reglas de decisión:
    1. Se despacha el proceso que lleva más tiempo en la cola de listos (el
       de menor tiempo de llegada).
    2. Empate (misma llegada): se respeta el orden de registro del proceso
       (orden del archivo o de creación).
    3. Si la cola está vacía, la CPU queda ociosa hasta la siguiente llegada.

Transiciones que produce: NUEVO -> LISTO -> EJECUTANDO -> TERMINADO.
"""

from collections import deque

from core.algoritmos.base import Algoritmo
from core.proceso import Proceso
from core.scheduler import ResultadoSimulacion, Simulacion


class FCFS(Algoritmo):
    nombre = "FCFS"

    def planificar(self, procesos: list[Proceso]) -> ResultadoSimulacion:
        sim = Simulacion(procesos)
        cola_listos: deque[Proceso] = deque()

        while sim.hay_llegadas_pendientes or cola_listos:
            # 1. Los que ya llegaron entran al final de la cola, en orden de
            #    llegada (y de registro si llegaron juntos).
            cola_listos.extend(sim.admitir_llegadas())

            # 2. Cola vacía: la CPU espera ociosa la siguiente llegada.
            if not cola_listos:
                sim.esperar_hasta(sim.proxima_llegada)
                continue

            # 3. Se despacha el primero y se ejecuta completo (sin desalojo).
            proceso = cola_listos.popleft()
            sim.despachar(proceso)
            sim.ejecutar(proceso)

        return sim.resultado(self.nombre)
