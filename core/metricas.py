"""Cálculo de métricas por proceso y del sistema (sección 3.3 y FAQ #5 del enunciado).

Fórmulas obligatorias:
    - Retorno (TAT) = fin - llegada
    - Espera (WT) = retorno - rafaga
    - Respuesta (RT) = inicio - llegada
    - Promedios = suma / número de procesos
    - Utilización de CPU (%) = (tiempo_cpu_ocupada / tiempo_total) * 100
"""

from dataclasses import dataclass

from core.scheduler import ResultadoSimulacion


@dataclass
class MetricasProceso:
    """Métricas individuales calculadas para un proceso terminado."""

    id: str
    retorno: int      # fin - llegada
    espera: int       # retorno - rafaga
    respuesta: int    # inicio - llegada


@dataclass
class MetricasSistema:
    """Métricas agregadas de una corrida completa de un algoritmo."""

    algoritmo: str
    por_proceso: list[MetricasProceso]
    retorno_promedio: float
    espera_promedio: float
    respuesta_promedio: float
    utilizacion_cpu: float   # porcentaje en [0, 100]


def calcular_metricas(resultado: ResultadoSimulacion) -> MetricasSistema:
    """Calcula las métricas por proceso y del sistema para una simulación."""
    raise NotImplementedError("Pendiente: módulo de analítica (Luis Maduro)")


def mejor_algoritmo(metricas: list[MetricasSistema]) -> MetricasSistema:
    """Selecciona el mejor algoritmo del caso (criterio base: menor espera promedio)."""
    raise NotImplementedError("Pendiente: módulo de analítica (Luis Maduro)")
