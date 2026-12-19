"""Interfaz común de todos los algoritmos de planificación de CPU."""

from abc import ABC, abstractmethod

from core.proceso import Proceso
from core.scheduler import ResultadoSimulacion


class Algoritmo(ABC):
    """Clase base abstracta: cada algoritmo implementa `planificar`."""

    nombre: str = "Algoritmo"

    @abstractmethod
    def planificar(self, procesos: list[Proceso]) -> ResultadoSimulacion:
        """Simula la planificación con un reloj discreto (sin hilos reales).

        Debe actualizar `estado`, `inicio`, `fin` y `restante` de cada proceso
        y registrar todos los tramos del diagrama de Gantt (incluyendo los de
        CPU ociosa con `id=None`).

        La forma recomendada es usar `core.scheduler.Simulacion`, que lleva el
        reloj, los estados, el Gantt y verifica la simulación al terminar
        (ver FCFS y SJF como ejemplo).
        """
