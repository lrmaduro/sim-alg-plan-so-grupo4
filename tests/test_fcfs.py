"""
test_fcfs.py — Pruebas del algoritmo FCFS.

Los resultados esperados de los conjuntos 1, 2 y 3 se calcularon a mano
(ver data/RESULTADOS_ESPERADOS.md).
"""

from __future__ import annotations

import pytest

from core.algoritmos import FCFS
from core.scheduler import simular
from tests.utilidades import crear, gantt, resumen, tabla


@pytest.fixture
def fcfs() -> FCFS:
    return FCFS()


# ---------------------------------------------------------------------------
# Conjuntos obligatorios del enunciado
# ---------------------------------------------------------------------------

def test_conjunto1(fcfs, conjunto1):
    r = simular(fcfs, conjunto1)
    assert gantt(r) == [(0, 8, "P1"), (8, 12, "P2"), (12, 21, "P3"),
                        (21, 26, "P4")]
    #                (inicio, fin, retorno, espera, respuesta)
    assert tabla(r) == {"P1": (0, 8, 8, 0, 0),
                        "P2": (8, 12, 11, 7, 7),
                        "P3": (12, 21, 19, 10, 10),
                        "P4": (21, 26, 23, 18, 18)}
    assert resumen(r).retorno_promedio == pytest.approx(15.25)
    assert resumen(r).espera_promedio == pytest.approx(8.75)
    assert resumen(r).respuesta_promedio == pytest.approx(8.75)
    assert resumen(r).utilizacion_cpu == pytest.approx(100.0)
    assert resumen(r).tiempo_total == 26


def test_conjunto2(fcfs, conjunto2):
    r = simular(fcfs, conjunto2)
    assert gantt(r) == [(0, 10, "P1"), (10, 13, "P2"), (13, 19, "P3"),
                        (19, 20, "P4"), (20, 24, "P5")]
    assert tabla(r) == {"P1": (0, 10, 10, 0, 0),
                        "P2": (10, 13, 11, 8, 8),
                        "P3": (13, 19, 15, 9, 9),
                        "P4": (19, 20, 14, 13, 13),
                        "P5": (20, 24, 16, 12, 12)}
    assert resumen(r).retorno_promedio == pytest.approx(13.2)
    assert resumen(r).espera_promedio == pytest.approx(8.4)
    assert resumen(r).respuesta_promedio == pytest.approx(8.4)
    assert resumen(r).utilizacion_cpu == pytest.approx(100.0)


def test_conjunto_bordes_personal(fcfs, conjunto_bordes):
    r = simular(fcfs, conjunto_bordes)
    assert gantt(r) == [(0, 6, "P2"), (6, 8, "P3"), (8, 12, "P1"),
                        (12, 14, "P6"), (14, 18, None), (18, 21, "P4"),
                        (21, 24, "P5")]
    assert tabla(r) == {"P1": (8, 12, 9, 5, 5),
                        "P2": (0, 6, 6, 0, 0),
                        "P3": (6, 8, 8, 6, 6),
                        "P4": (18, 21, 3, 0, 0),
                        "P5": (21, 24, 6, 3, 3),
                        "P6": (12, 14, 9, 7, 7)}
    assert resumen(r).retorno_promedio == pytest.approx(41 / 6)
    assert resumen(r).espera_promedio == pytest.approx(3.5)
    assert resumen(r).utilizacion_cpu == pytest.approx(20 / 24 * 100)
    assert resumen(r).tiempo_cpu_ociosa == 4


# ---------------------------------------------------------------------------
# Casos extremos
# ---------------------------------------------------------------------------

def test_un_solo_proceso(fcfs):
    r = simular(fcfs, crear([("A", 0, 7)]))
    assert gantt(r) == [(0, 7, "A")]
    assert tabla(r) == {"A": (0, 7, 7, 0, 0)}
    assert resumen(r).utilizacion_cpu == pytest.approx(100.0)


def test_primer_proceso_llega_tarde(fcfs):
    # La CPU está ociosa de 0 a 5 y eso cuenta en la utilización.
    r = simular(fcfs, crear([("A", 5, 5)]))
    assert gantt(r) == [(0, 5, None), (5, 10, "A")]
    assert tabla(r) == {"A": (5, 10, 5, 0, 0)}
    assert resumen(r).utilizacion_cpu == pytest.approx(50.0)
    assert resumen(r).tiempo_total == 10


def test_llegadas_simultaneas_respetan_orden_de_registro(fcfs):
    # Llegan juntos: FCFS no mira la ráfaga ni el nombre, sino el orden
    # en que se registraron.
    r = simular(fcfs, crear([("P3", 0, 1), ("P1", 0, 9), ("P2", 0, 4)]))
    assert r.orden_ejecucion == ["P3", "P1", "P2"]


def test_entrada_desordenada_se_atiende_por_llegada(fcfs):
    r = simular(fcfs, crear([("C", 9, 1), ("A", 0, 3), ("B", 2, 2)]))
    assert gantt(r) == [(0, 3, "A"), (3, 5, "B"), (5, 9, None),
                        (9, 10, "C")]


def test_llegada_justo_al_terminar_no_genera_ocio(fcfs):
    r = simular(fcfs, crear([("A", 0, 4), ("B", 4, 2)]))
    assert gantt(r) == [(0, 4, "A"), (4, 6, "B")]
    assert tabla(r)["B"] == (4, 6, 2, 0, 0)


def test_varios_huecos_de_cpu_ociosa(fcfs):
    r = simular(fcfs, crear([("A", 2, 1), ("B", 5, 2), ("C", 10, 1)]))
    assert gantt(r) == [(0, 2, None), (2, 3, "A"), (3, 5, None),
                        (5, 7, "B"), (7, 10, None), (10, 11, "C")]
    assert resumen(r).tiempo_cpu_ocupada == 4
    assert resumen(r).tiempo_cpu_ociosa == 7


def test_proceso_largo_retrasa_a_los_cortos_efecto_convoy(fcfs):
    r = simular(fcfs, crear([("Largo", 0, 100), ("C1", 1, 1),
                            ("C2", 1, 1)]))
    assert tabla(r)["C1"] == (100, 101, 100, 99, 99)
    assert tabla(r)["C2"] == (101, 102, 101, 100, 100)


def test_tiempos_muy_grandes(fcfs):
    r = simular(fcfs, crear([("A", 10**12, 3), ("B", 0, 10**9)]))
    assert gantt(r) == [(0, 10**9, "B"), (10**9, 10**12, None),
                        (10**12, 10**12 + 3, "A")]


def test_ids_no_ordenados_alfabeticamente(fcfs):
    # El orden de registro manda, no el orden alfabético ("P10" < "P2").
    r = simular(fcfs, crear([("P10", 0, 2), ("P2", 0, 2)]))
    assert r.orden_ejecucion == ["P10", "P2"]


def test_conjunto3_del_equipo(fcfs, conjunto3):
    # casos/conjunto3.csv: llegadas simultáneas en t=0 y CPU ociosa 15..17.
    r = simular(fcfs, conjunto3)
    assert gantt(r) == [(0, 5, "P1"), (5, 8, "P2"), (8, 15, "P3"),
                        (15, 17, None), (17, 19, "P4")]
    assert tabla(r) == {"P1": (0, 5, 5, 0, 0),
                        "P2": (5, 8, 8, 5, 5),
                        "P3": (8, 15, 13, 6, 6),
                        "P4": (17, 19, 2, 0, 0)}
    assert resumen(r).espera_promedio == pytest.approx(2.75)
    assert resumen(r).utilizacion_cpu == pytest.approx(17 / 19 * 100)


def test_archivos_de_casos_dan_los_mismos_resultados():
    from tests.conftest import CASOS
    from utils.archivos import cargar_procesos
    r = simular(FCFS(), cargar_procesos(CASOS / "conjunto2.csv"))
    assert resumen(r).espera_promedio == pytest.approx(8.4)
