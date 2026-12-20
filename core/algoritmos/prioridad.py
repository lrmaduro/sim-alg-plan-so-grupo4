"""Planificación por Prioridades (menor número = mayor prioridad), con o sin desalojo.

La cola de listos usa un montículo con prioridad, llegada y orden de registro
como claves de desempate.
"""

import heapq

from core.algoritmos.base import Algoritmo
from core.proceso import Proceso
from core.scheduler import ResultadoSimulacion, Simulacion


class Prioridad(Algoritmo):
    nombre = "Prioridades"

    def __init__(self, desalojo: bool = False) -> None:
        self.desalojo = desalojo

    def planificar(self, procesos: list[Proceso]) -> ResultadoSimulacion:
        sim = Simulacion(procesos)
        cola_listos: list[tuple[int, int, int, Proceso]] = []
        proceso_actual: Proceso | None = None

        def admitir_llegadas() -> None:
            for proceso in sim.admitir_llegadas():
                heapq.heappush(
                    cola_listos,
                    (proceso.prioridad, proceso.llegada, proceso.orden,
                     proceso),
                )

        while (sim.hay_llegadas_pendientes or cola_listos
               or proceso_actual is not None):
            admitir_llegadas()

            if proceso_actual is None:
                if not cola_listos:
                    sim.esperar_hasta(sim.proxima_llegada)
                    continue
                *_, proceso_actual = heapq.heappop(cola_listos)
                sim.despachar(proceso_actual)

            if not self.desalojo:
                sim.ejecutar(proceso_actual)
                proceso_actual = None
                continue

            proxima_llegada = sim.proxima_llegada
            unidades = proceso_actual.restante
            if proxima_llegada is not None:
                unidades = min(unidades, proxima_llegada - sim.reloj)
            sim.ejecutar(proceso_actual, unidades)

            if proceso_actual.terminado:
                proceso_actual = None
                continue

            admitir_llegadas()
            if (cola_listos
                    and cola_listos[0][0] < proceso_actual.prioridad):
                sim.desalojar(proceso_actual)
                heapq.heappush(
                    cola_listos,
                    (proceso_actual.prioridad, proceso_actual.llegada,
                     proceso_actual.orden, proceso_actual),
                )
                proceso_actual = None

        return sim.resultado(self.nombre)
