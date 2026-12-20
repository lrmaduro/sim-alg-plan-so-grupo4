"""Cálculo de métricas por proceso y del sistema (sección 3.3 y FAQ #5 del enunciado).

Módulo analítico independiente de la interfaz de usuario (usa únicamente la
librería estándar de Python).

Fórmulas obligatorias:
    - Tiempo de Retorno (TAT)      = fin - llegada
    - Tiempo de Espera (WT)        = retorno - rafaga
    - Tiempo de Respuesta (RT)     = inicio - llegada
    - Promedios del sistema        = suma(métrica) / número de procesos
    - Utilización de CPU (%)       = (tiempo_cpu_ocupada / tiempo_total) * 100

Criterio de selección del mejor algoritmo:
    1. Menor tiempo promedio de espera (WT promedio).
    2. Desempate 1: menor tiempo promedio de retorno (TAT promedio).
    3. Desempate 2: menor tiempo promedio de respuesta (RT promedio).
    4. Desempate 3: mayor porcentaje de utilización de CPU.
"""

from __future__ import annotations

from dataclasses import dataclass
from statistics import fmean
from typing import Sequence

from core.scheduler import ResultadoSimulacion


@dataclass
class MetricasProceso:
    """Métricas individuales calculadas para un proceso terminado."""

    id: str
    retorno: int      # fin - llegada (Turnaround Time, TAT)
    espera: int       # retorno - rafaga (Waiting Time, WT)
    respuesta: int    # inicio - llegada (Response Time, RT)


@dataclass
class MetricasSistema:
    """Métricas agregadas de una corrida completa de un algoritmo."""

    algoritmo: str
    por_proceso: list[MetricasProceso]
    retorno_promedio: float
    espera_promedio: float
    respuesta_promedio: float
    utilizacion_cpu: float   # porcentaje en [0.0, 100.0]


def _clave_comparacion(metricas: MetricasSistema) -> tuple[float, float, float, float]:
    """Clave de ordenamiento para comparar algoritmos (menor tupla = mejor)."""
    return (
        metricas.espera_promedio,
        metricas.retorno_promedio,
        metricas.respuesta_promedio,
        -metricas.utilizacion_cpu,
    )


def _calcular_utilizacion_cpu(resultado: ResultadoSimulacion) -> float:
    """Calcula el porcentaje de utilización de CPU en [0.0, 100.0].

    Usa los intervalos del diagrama de Gantt cuando están presentes; si el
    resultado fue construido manualmente sin Gantt, calcula el tiempo total a
    partir del mayor instante de finalización y el tiempo ocupado como la suma
    de las ráfagas de los procesos.
    """
    if resultado.gantt:
        for tramo in resultado.gantt:
            if tramo.inicio < 0 or tramo.fin < tramo.inicio:
                raise ValueError(
                    f"Tramo de Gantt inválido: [{tramo.inicio}, {tramo.fin})."
                )
        tiempo_total = max(tramo.fin for tramo in resultado.gantt)
        tiempo_ocupado = sum(
            tramo.duracion for tramo in resultado.gantt if not tramo.ocioso
        )
    else:
        tiempo_total = max(
            p.fin for p in resultado.procesos if p.fin is not None
        )
        tiempo_ocupado = sum(p.rafaga for p in resultado.procesos)

    if tiempo_total <= 0:
        return 0.0
    if tiempo_ocupado > tiempo_total:
        raise ValueError(
            "El tiempo ocupado de CPU excede el tiempo total de simulación "
            f"({tiempo_ocupado} > {tiempo_total})."
        )
    return (tiempo_ocupado / tiempo_total) * 100.0


def calcular_metricas(resultado: ResultadoSimulacion) -> MetricasSistema:
    """Calcula las métricas por proceso y del sistema para una simulación.

    Valida que todos los procesos hayan finalizado y tengan instantes de
    inicio y fin coherentes antes de aplicar las fórmulas del enunciado.
    """
    if not isinstance(resultado, ResultadoSimulacion):
        raise ValueError(
            "Se esperaba un ResultadoSimulacion válido para calcular métricas."
        )
    if not resultado.procesos:
        raise ValueError(
            "La simulación no contiene procesos para calcular métricas."
        )

    por_proceso: list[MetricasProceso] = []
    for proceso in resultado.procesos:
        if not proceso.terminado or proceso.inicio is None or proceso.fin is None:
            raise ValueError(
                f"El proceso '{proceso.id}' no ha finalizado o carece de "
                "tiempos de inicio/fin."
            )
        if proceso.inicio < proceso.llegada:
            raise ValueError(
                f"El proceso '{proceso.id}' tiene inicio ({proceso.inicio}) "
                f"anterior a su llegada ({proceso.llegada})."
            )
        if proceso.fin < proceso.inicio + proceso.rafaga:
            raise ValueError(
                f"El proceso '{proceso.id}' tiene fin ({proceso.fin}) "
                f"inconsistente con inicio ({proceso.inicio}) y ráfaga "
                f"({proceso.rafaga})."
            )

        retorno = proceso.fin - proceso.llegada
        espera = retorno - proceso.rafaga
        respuesta = proceso.inicio - proceso.llegada

        por_proceso.append(
            MetricasProceso(
                id=proceso.id,
                retorno=retorno,
                espera=espera,
                respuesta=respuesta,
            )
        )

    return MetricasSistema(
        algoritmo=resultado.algoritmo,
        por_proceso=por_proceso,
        retorno_promedio=fmean(m.retorno for m in por_proceso),
        espera_promedio=fmean(m.espera for m in por_proceso),
        respuesta_promedio=fmean(m.respuesta for m in por_proceso),
        utilizacion_cpu=_calcular_utilizacion_cpu(resultado),
    )


def mejor_algoritmo(metricas: Sequence[MetricasSistema]) -> MetricasSistema:
    """Selecciona el mejor algoritmo del caso según el criterio comparativo.

    Prioriza el menor tiempo promedio de espera; en caso de empate desempata
    por menor tiempo promedio de retorno, luego menor tiempo promedio de
    respuesta y finalmente mayor utilización de CPU.
    """
    if not metricas:
        raise ValueError(
            "Se requiere al menos un objeto MetricasSistema para seleccionar "
            "el mejor algoritmo."
        )
    for item in metricas:
        if not isinstance(item, MetricasSistema):
            raise ValueError(
                "Todos los elementos deben ser instancias de MetricasSistema "
                f"(se recibió {type(item).__name__})."
            )
    return min(metricas, key=_clave_comparacion)


def generar_comparativa(
    metricas: Sequence[MetricasSistema],
) -> list[dict[str, object]]:
    """Construye una tabla comparativa estructurada entre múltiples algoritmos.

    Devuelve una lista de diccionarios (sin valores nulos) ordenada de mejor a
    peor según el mismo criterio que ``mejor_algoritmo``, indicando la
    posición en el ranking y si corresponde al algoritmo ganador.
    """
    ganador = mejor_algoritmo(metricas)
    ordenadas = sorted(metricas, key=_clave_comparacion)
    return [
        {
            "posicion": posicion,
            "algoritmo": item.algoritmo,
            "retorno_promedio": round(item.retorno_promedio, 4),
            "espera_promedio": round(item.espera_promedio, 4),
            "respuesta_promedio": round(item.respuesta_promedio, 4),
            "utilizacion_cpu": round(item.utilizacion_cpu, 4),
            "es_mejor": item is ganador,
        }
        for posicion, item in enumerate(ordenadas, start=1)
    ]
