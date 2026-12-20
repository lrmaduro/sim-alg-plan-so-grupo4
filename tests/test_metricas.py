"""Pruebas del cálculo de métricas por proceso, promedios, % CPU y mejor algoritmo.

Valida las fórmulas obligatorias del enunciado (TAT, WT, RT, promedios y
utilización de CPU) contra cálculos verificados a mano sobre los conjuntos 1, 2
y 3, escenarios apropiativos (donde RT != WT), CPU ociosa, desempates y casos
inválidos.
"""

import pytest

from core.algoritmos import FCFS, SJF
from core.metricas import (
    MetricasProceso,
    MetricasSistema,
    calcular_metricas,
    generar_comparativa,
    mejor_algoritmo,
)
from core.proceso import Estado, Proceso
from core.scheduler import ResultadoSimulacion, Tramo, simular


def test_calcular_metricas_basico():
    p1 = Proceso(
        "P1",
        llegada=0,
        rafaga=4,
        prioridad=1,
        estado=Estado.TERMINADO,
        restante=0,
        inicio=0,
        fin=4,
    )
    p2 = Proceso(
        "P2",
        llegada=1,
        rafaga=2,
        prioridad=2,
        estado=Estado.TERMINADO,
        restante=0,
        inicio=4,
        fin=6,
    )
    resultado = ResultadoSimulacion(
        algoritmo="FCFS",
        procesos=[p1, p2],
        gantt=[Tramo("P1", 0, 4), Tramo("P2", 4, 6)],
    )
    m = calcular_metricas(resultado)
    assert m.algoritmo == "FCFS"
    assert m.por_proceso == [
        MetricasProceso(id="P1", retorno=4, espera=0, respuesta=0),
        MetricasProceso(id="P2", retorno=5, espera=3, respuesta=3),
    ]
    assert m.retorno_promedio == pytest.approx(4.5)
    assert m.espera_promedio == pytest.approx(1.5)
    assert m.respuesta_promedio == pytest.approx(1.5)
    assert m.utilizacion_cpu == pytest.approx(100.0)


def test_metricas_conjunto1_fcfs_y_sjf(conjunto1):
    m_fcfs = calcular_metricas(simular(FCFS(), conjunto1))
    assert [(p.id, p.retorno, p.espera, p.respuesta) for p in m_fcfs.por_proceso] == [
        ("P1", 8, 0, 0),
        ("P2", 11, 7, 7),
        ("P3", 19, 10, 10),
        ("P4", 23, 18, 18),
    ]
    assert m_fcfs.retorno_promedio == pytest.approx(15.25)
    assert m_fcfs.espera_promedio == pytest.approx(8.75)
    assert m_fcfs.respuesta_promedio == pytest.approx(8.75)
    assert m_fcfs.utilizacion_cpu == pytest.approx(100.0)

    m_sjf = calcular_metricas(simular(SJF(), conjunto1))
    assert [(p.id, p.retorno, p.espera, p.respuesta) for p in m_sjf.por_proceso] == [
        ("P1", 8, 0, 0),
        ("P2", 11, 7, 7),
        ("P3", 24, 15, 15),
        ("P4", 14, 9, 9),
    ]
    assert m_sjf.retorno_promedio == pytest.approx(14.25)
    assert m_sjf.espera_promedio == pytest.approx(7.75)
    assert m_sjf.respuesta_promedio == pytest.approx(7.75)
    assert m_sjf.utilizacion_cpu == pytest.approx(100.0)

    assert mejor_algoritmo([m_fcfs, m_sjf]).algoritmo == "SJF"


def test_metricas_conjunto2_fcfs_y_sjf(conjunto2):
    m_fcfs = calcular_metricas(simular(FCFS(), conjunto2))
    assert m_fcfs.retorno_promedio == pytest.approx(13.20)
    assert m_fcfs.espera_promedio == pytest.approx(8.40)
    assert m_fcfs.respuesta_promedio == pytest.approx(8.40)
    assert m_fcfs.utilizacion_cpu == pytest.approx(100.0)

    m_sjf = calcular_metricas(simular(SJF(), conjunto2))
    assert m_sjf.retorno_promedio == pytest.approx(11.40)
    assert m_sjf.espera_promedio == pytest.approx(6.60)
    assert m_sjf.respuesta_promedio == pytest.approx(6.60)
    assert m_sjf.utilizacion_cpu == pytest.approx(100.0)

    assert mejor_algoritmo([m_fcfs, m_sjf]).algoritmo == "SJF"


def test_metricas_conjunto3_con_cpu_ociosa(conjunto3):
    m_fcfs = calcular_metricas(simular(FCFS(), conjunto3))
    assert m_fcfs.retorno_promedio == pytest.approx(7.00)
    assert m_fcfs.espera_promedio == pytest.approx(2.75)
    assert m_fcfs.respuesta_promedio == pytest.approx(2.75)
    assert m_fcfs.utilizacion_cpu == pytest.approx((17 / 19) * 100.0)

    m_sjf = calcular_metricas(simular(SJF(), conjunto3))
    assert m_sjf.retorno_promedio == pytest.approx(6.50)
    assert m_sjf.espera_promedio == pytest.approx(2.25)
    assert m_sjf.respuesta_promedio == pytest.approx(2.25)
    assert m_sjf.utilizacion_cpu == pytest.approx((17 / 19) * 100.0)

    assert mejor_algoritmo([m_fcfs, m_sjf]).algoritmo == "SJF"


def test_metricas_escenario_apropiativo_rt_distinto_de_wt():
    """En algoritmos apropiativos (p. ej. Round Robin q=4) RT != WT."""
    procesos = [
        Proceso("P1", 0, 8, 3, Estado.TERMINADO, 0, inicio=0, fin=20),
        Proceso("P2", 1, 4, 1, Estado.TERMINADO, 0, inicio=4, fin=8),
        Proceso("P3", 2, 9, 4, Estado.TERMINADO, 0, inicio=8, fin=26),
        Proceso("P4", 3, 5, 2, Estado.TERMINADO, 0, inicio=12, fin=25),
    ]
    gantt = [
        Tramo("P1", 0, 4),
        Tramo("P2", 4, 8),
        Tramo("P3", 8, 12),
        Tramo("P4", 12, 16),
        Tramo("P1", 16, 20),
        Tramo("P3", 20, 24),
        Tramo("P4", 24, 25),
        Tramo("P3", 25, 26),
    ]
    m = calcular_metricas(ResultadoSimulacion("Round Robin (q=4)", procesos, gantt))
    assert [(p.id, p.retorno, p.espera, p.respuesta) for p in m.por_proceso] == [
        ("P1", 20, 12, 0),
        ("P2", 7, 3, 3),
        ("P3", 24, 15, 6),
        ("P4", 22, 17, 9),
    ]
    assert m.retorno_promedio == pytest.approx(18.25)
    assert m.espera_promedio == pytest.approx(11.75)
    assert m.respuesta_promedio == pytest.approx(4.50)
    assert m.utilizacion_cpu == pytest.approx(100.0)


def test_metricas_un_solo_proceso_con_cpu_ociosa_inicial():
    resultado = simular(FCFS(), [Proceso("P1", llegada=5, rafaga=5, prioridad=1)])
    m = calcular_metricas(resultado)
    assert m.por_proceso == [MetricasProceso("P1", retorno=5, espera=0, respuesta=0)]
    assert m.retorno_promedio == pytest.approx(5.0)
    assert m.espera_promedio == pytest.approx(0.0)
    assert m.respuesta_promedio == pytest.approx(0.0)
    assert m.utilizacion_cpu == pytest.approx(50.0)


def test_metricas_sin_gantt_usa_respaldo_por_procesos():
    p1 = Proceso("P1", 2, 4, 1, Estado.TERMINADO, 0, inicio=2, fin=6)
    m = calcular_metricas(ResultadoSimulacion("Manual", [p1], gantt=[]))
    assert m.utilizacion_cpu == pytest.approx((4 / 6) * 100.0)


def test_mejor_algoritmo_elige_menor_espera_promedio():
    a = MetricasSistema("FCFS", [], 15.25, 8.75, 8.75, 100.0)
    b = MetricasSistema("SJF", [], 14.25, 7.75, 7.75, 100.0)
    c = MetricasSistema("RR", [], 18.25, 11.75, 4.50, 100.0)
    assert mejor_algoritmo([a, b, c]) is b


def test_mejor_algoritmo_desempates():
    # Empate en espera -> gana menor retorno
    a = MetricasSistema("A", [], 12.0, 5.0, 5.0, 90.0)
    b = MetricasSistema("B", [], 10.0, 5.0, 5.0, 90.0)
    assert mejor_algoritmo([a, b]) is b

    # Empate en espera y retorno -> gana menor respuesta
    c = MetricasSistema("C", [], 10.0, 5.0, 4.0, 90.0)
    d = MetricasSistema("D", [], 10.0, 5.0, 2.5, 90.0)
    assert mejor_algoritmo([c, d]) is d

    # Empate en espera, retorno y respuesta -> gana mayor utilización de CPU
    e = MetricasSistema("E", [], 10.0, 5.0, 2.5, 85.0)
    f = MetricasSistema("F", [], 10.0, 5.0, 2.5, 95.0)
    assert mejor_algoritmo([e, f]) is f


def test_generar_comparativa_ordena_y_marca_ganador(conjunto1):
    m_fcfs = calcular_metricas(simular(FCFS(), conjunto1))
    m_sjf = calcular_metricas(simular(SJF(), conjunto1))
    tabla = generar_comparativa([m_fcfs, m_sjf])

    assert len(tabla) == 2
    assert tabla[0]["posicion"] == 1
    assert tabla[0]["algoritmo"] == "SJF"
    assert tabla[0]["es_mejor"] is True
    assert tabla[1]["posicion"] == 2
    assert tabla[1]["algoritmo"] == "FCFS"
    assert tabla[1]["es_mejor"] is False


def test_calcular_metricas_rechaza_entradas_invalidas():
    with pytest.raises(ValueError):
        calcular_metricas(ResultadoSimulacion("FCFS", [], []))

    sin_terminar = Proceso("P1", 0, 5, 1)
    with pytest.raises(ValueError):
        calcular_metricas(ResultadoSimulacion("FCFS", [sin_terminar], []))

    inicio_invalido = Proceso("P1", 5, 3, 1, Estado.TERMINADO, 0, inicio=2, fin=5)
    with pytest.raises(ValueError):
        calcular_metricas(ResultadoSimulacion("FCFS", [inicio_invalido], []))

    fin_invalido = Proceso("P1", 0, 5, 1, Estado.TERMINADO, 0, inicio=0, fin=3)
    with pytest.raises(ValueError):
        calcular_metricas(ResultadoSimulacion("FCFS", [fin_invalido], []))

    with pytest.raises(ValueError):
        mejor_algoritmo([])
