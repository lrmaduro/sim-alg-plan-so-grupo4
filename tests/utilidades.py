"""Funciones auxiliares para las pruebas de PCB, motor, FCFS y SJF.

`tiempos()` y `resumen()` calculan los tiempos de cada proceso y los
promedios directamente desde el resultado, solo para verificar los
algoritmos; el módulo oficial de métricas es core/metricas.py.
"""

from __future__ import annotations

from dataclasses import dataclass
from statistics import fmean

from core.proceso import Proceso
from core.scheduler import ResultadoSimulacion


def crear(filas: list[tuple]) -> list[Proceso]:
    """[(id, llegada, rafaga[, prioridad]), ...] -> [Proceso, ...]"""
    return [Proceso(*fila) for fila in filas]


@dataclass(frozen=True)
class Tiempos:
    id: str
    llegada: int
    rafaga: int
    inicio: int
    fin: int
    retorno: int
    espera: int
    respuesta: int


@dataclass(frozen=True)
class Resumen:
    retorno_promedio: float
    espera_promedio: float
    respuesta_promedio: float
    utilizacion_cpu: float
    tiempo_total: int
    tiempo_cpu_ocupada: int
    tiempo_cpu_ociosa: int


def tiempos(resultado: ResultadoSimulacion) -> dict[str, Tiempos]:
    """{id: Tiempos} en el orden de registro de los procesos."""
    return {p.id: Tiempos(p.id, p.llegada, p.rafaga, p.inicio, p.fin,
                          p.fin - p.llegada, p.fin - p.llegada - p.rafaga,
                          p.inicio - p.llegada)
            for p in resultado.procesos}


def resumen(resultado: ResultadoSimulacion) -> Resumen:
    t = list(tiempos(resultado).values())
    total = resultado.gantt[-1].fin
    ocupada = sum(x.rafaga for x in t)
    return Resumen(fmean(x.retorno for x in t), fmean(x.espera for x in t),
                   fmean(x.respuesta for x in t), ocupada / total * 100,
                   total, ocupada, total - ocupada)


def tabla(resultado: ResultadoSimulacion) -> dict[str, tuple]:
    """{id: (inicio, fin, retorno, espera, respuesta)}"""
    return {i: (x.inicio, x.fin, x.retorno, x.espera, x.respuesta)
            for i, x in tiempos(resultado).items()}


def gantt(resultado: ResultadoSimulacion) -> list[tuple]:
    """[(inicio, fin, id o None), ...]"""
    return [(t.inicio, t.fin, t.id) for t in resultado.gantt]
