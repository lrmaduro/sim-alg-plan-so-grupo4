"""Shortest Job First (SJF) no apropiativo: al liberarse la CPU elige la menor ráfaga.

Teoría: entre los procesos que YA llegaron se elige el de ráfaga más corta.
Es no apropiativo (como pide el enunciado): si llega uno más corto mientras
otro se ejecuta, espera a que el actual termine. Con llegadas simultáneas,
SJF minimiza el tiempo de espera promedio. En un sistema real la ráfaga se
estima; aquí es un dato del proceso. Limitación propia del algoritmo: un
proceso largo puede sufrir inanición si siguen llegando procesos cortos.

Estructura de datos: montículo mínimo (heapq) con tuplas
(rafaga, llegada, orden, proceso). Se usa el orden de registro y no el ID
para desempatar: comparar IDs como texto ordenaría "P10" antes que "P2".

Reglas de decisión:
    1. Solo compiten los procesos con llegada <= reloj; uno que llega justo
       cuando la CPU se libera también compite.
    2. Gana la ráfaga más corta.
    3. Empate en ráfaga: gana el que llegó primero (criterio FCFS).
    4. Empate en ráfaga y llegada: gana el registrado primero.
    5. Si no ha llegado nadie, la CPU queda ociosa hasta la siguiente
       llegada, y en ese instante compiten TODOS los que llegan juntos.

Transiciones que produce: NUEVO -> LISTO -> EJECUTANDO -> TERMINADO.
"""

import heapq

from core.algoritmos.base import Algoritmo
from core.proceso import Proceso
from core.scheduler import ResultadoSimulacion, Simulacion


class SJF(Algoritmo):
    nombre = "SJF"

    def planificar(self, procesos: list[Proceso]) -> ResultadoSimulacion:
        sim = Simulacion(procesos)
        # El orden de registro es único: nunca se llega a comparar el proceso.
        cola_listos: list[tuple[int, int, int, Proceso]] = []

        while sim.hay_llegadas_pendientes or cola_listos:
            # 1. Los procesos que ya llegaron entran a la cola de listos.
            for proceso in sim.admitir_llegadas():
                heapq.heappush(
                    cola_listos,
                    (proceso.rafaga, proceso.llegada, proceso.orden, proceso),
                )

            # 2. Nadie ha llegado: la CPU espera ociosa la siguiente llegada
            #    (en la próxima vuelta se admiten todos los de ese instante).
            if not cola_listos:
                sim.esperar_hasta(sim.proxima_llegada)
                continue

            # 3. Se elige la ráfaga más corta y se ejecuta completa.
            *_, proceso = heapq.heappop(cola_listos)
            sim.despachar(proceso)
            sim.ejecutar(proceso)

        return sim.resultado(self.nombre)
