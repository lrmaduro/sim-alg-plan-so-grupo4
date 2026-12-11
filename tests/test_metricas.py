"""Pruebas del cálculo de métricas por proceso, promedios, % CPU y mejor algoritmo.

Se activan (quitando `@pytest.mark.skip`) al implementar `core/metricas.py`.
"""

import pytest

from core.metricas import calcular_metricas, mejor_algoritmo
from core.proceso import Estado, Proceso
from core.scheduler import ResultadoSimulacion, Tramo


@pytest.mark.skip(reason="calcular_metricas pendiente de implementar")
def test_calcular_metricas_basico():
    p1 = Proceso("P1", llegada=0, rafaga=4, prioridad=1, estado=Estado.TERMINADO, restante=0, inicio=0, fin=4)
    p2 = Proceso("P2", llegada=1, rafaga=2, prioridad=2, estado=Estado.TERMINADO, restante=0, inicio=4, fin=6)
    resultado = ResultadoSimulacion(
        algoritmo="FCFS",
        procesos=[p1, p2],
        gantt=[Tramo("P1", 0, 4), Tramo("P2", 4, 6)],
    )
    m = calcular_metricas(resultado)
    assert m.retorno_promedio == pytest.approx(4.5)
    assert m.espera_promedio == pytest.approx(1.5)
    assert m.respuesta_promedio == pytest.approx(1.5)
    assert m.utilizacion_cpu == pytest.approx(100.0)


@pytest.mark.skip(reason="mejor_algoritmo pendiente de implementar")
def test_mejor_algoritmo_elige_menor_espera_promedio():
    assert callable(mejor_algoritmo)
