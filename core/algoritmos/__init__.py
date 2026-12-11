"""Registro de algoritmos de planificación disponibles, indexados por clave corta."""

from core.algoritmos.base import Algoritmo
from core.algoritmos.fcfs import FCFS
from core.algoritmos.prioridad import Prioridad
from core.algoritmos.round_robin import RoundRobin
from core.algoritmos.sjf import SJF

ALGORITMOS: dict[str, type[Algoritmo]] = {
    "fcfs": FCFS,
    "sjf": SJF,
    "rr": RoundRobin,
    "prioridad": Prioridad,
}

__all__ = ["Algoritmo", "ALGORITMOS", "FCFS", "SJF", "RoundRobin", "Prioridad"]
