"""
test_sjf.py — Pruebas del algoritmo SJF no apropiativo.

Los resultados esperados de los conjuntos 1, 2 y 3 se calcularon a mano
(ver data/RESULTADOS_ESPERADOS.md).
"""

from __future__ import annotations

import pytest

from core.algoritmos import SJF
from core.scheduler import simular
from tests.utilidades import crear, gantt, resumen, tabla


@pytest.fixture
def sjf() -> SJF:
    return SJF()


# ---------------------------------------------------------------------------
# Conjuntos obligatorios del enunciado
# ---------------------------------------------------------------------------

def test_conjunto1(sjf, conjunto1):
    r = simular(sjf, conjunto1)
    # En t=0 solo está P1; en t=8 compiten P2(4), P4(5) y P3(9).
    assert gantt(r) == [(0, 8, "P1"), (8, 12, "P2"), (12, 17, "P4"),
                        (17, 26, "P3")]
    #                (inicio, fin, retorno, espera, respuesta)
    assert tabla(r) == {"P1": (0, 8, 8, 0, 0),
                        "P2": (8, 12, 11, 7, 7),
                        "P3": (17, 26, 24, 15, 15),
                        "P4": (12, 17, 14, 9, 9)}
    assert resumen(r).retorno_promedio == pytest.approx(14.25)
    assert resumen(r).espera_promedio == pytest.approx(7.75)
    assert resumen(r).respuesta_promedio == pytest.approx(7.75)
    assert resumen(r).utilizacion_cpu == pytest.approx(100.0)


def test_conjunto2(sjf, conjunto2):
    r = simular(sjf, conjunto2)
    # En t=10 compiten P4(1), P2(3), P5(4) y P3(6).
    assert gantt(r) == [(0, 10, "P1"), (10, 11, "P4"), (11, 14, "P2"),
                        (14, 18, "P5"), (18, 24, "P3")]
    assert tabla(r) == {"P1": (0, 10, 10, 0, 0),
                        "P2": (11, 14, 12, 9, 9),
                        "P3": (18, 24, 20, 14, 14),
                        "P4": (10, 11, 5, 4, 4),
                        "P5": (14, 18, 10, 6, 6)}
    assert resumen(r).retorno_promedio == pytest.approx(11.4)
    assert resumen(r).espera_promedio == pytest.approx(6.6)
    assert resumen(r).respuesta_promedio == pytest.approx(6.6)
    assert resumen(r).utilizacion_cpu == pytest.approx(100.0)


def test_conjunto_bordes_personal(sjf, conjunto_bordes):
    r = simular(sjf, conjunto_bordes)
    assert gantt(r) == [(0, 2, "P3"), (2, 8, "P2"), (8, 10, "P6"),
                        (10, 14, "P1"), (14, 18, None), (18, 21, "P4"),
                        (21, 24, "P5")]
    assert tabla(r) == {"P1": (10, 14, 11, 7, 7),
                        "P2": (2, 8, 8, 2, 2),
                        "P3": (0, 2, 2, 0, 0),
                        "P4": (18, 21, 3, 0, 0),
                        "P5": (21, 24, 6, 3, 3),
                        "P6": (8, 10, 5, 3, 3)}
    assert resumen(r).retorno_promedio == pytest.approx(35 / 6)
    assert resumen(r).espera_promedio == pytest.approx(2.5)
    assert resumen(r).utilizacion_cpu == pytest.approx(20 / 24 * 100)


# ---------------------------------------------------------------------------
# Reglas de decisión y desempate
# ---------------------------------------------------------------------------

def test_llegadas_simultaneas_ordena_por_rafaga(sjf):
    r = simular(sjf, crear([("A", 0, 6), ("B", 0, 8), ("C", 0, 7),
                           ("D", 0, 3)]))
    assert r.orden_ejecucion == ["D", "A", "C", "B"]
    assert resumen(r).espera_promedio == pytest.approx(7.0)


def test_empate_de_rafaga_gana_el_que_llego_primero(sjf):
    # Registrados en otro orden para comprobar que decide la llegada.
    r = simular(sjf, crear([("C", 2, 3), ("A", 0, 5), ("B", 1, 3)]))
    assert r.orden_ejecucion == ["A", "B", "C"]


def test_empate_de_rafaga_y_llegada_gana_el_registrado_primero(sjf):
    r = simular(sjf, crear([("X", 0, 9), ("B", 1, 2), ("A", 1, 2)]))
    assert r.orden_ejecucion == ["X", "B", "A"]


def test_no_apropiativo_el_corto_espera_al_actual(sjf):
    r = simular(sjf, crear([("Largo", 0, 10), ("Corto", 1, 1)]))
    assert gantt(r) == [(0, 10, "Largo"), (10, 11, "Corto")]
    assert tabla(r)["Corto"] == (10, 11, 10, 9, 9)


def test_tras_cpu_ociosa_compiten_todos_los_que_llegan_juntos(sjf):
    # Error clásico: tomar el primero que llega tras el hueco. En t=5
    # llegan B(4) y C(1) y debe ganar C aunque B se registró antes.
    r = simular(sjf, crear([("A", 0, 2), ("B", 5, 4), ("C", 5, 1)]))
    assert gantt(r) == [(0, 2, "A"), (2, 5, None), (5, 6, "C"),
                        (6, 10, "B")]


def test_llega_justo_al_liberarse_la_cpu_y_compite(sjf):
    # En t=4 termina A; B llega en t=4 con ráfaga 1 y gana a C(3).
    r = simular(sjf, crear([("A", 0, 4), ("B", 4, 1), ("C", 1, 3)]))
    assert r.orden_ejecucion == ["A", "B", "C"]


def test_llega_despues_de_liberarse_la_cpu_y_no_compite(sjf):
    # En t=4 solo está C; B llega en t=5 y ya no puede quitarle el turno.
    r = simular(sjf, crear([("A", 0, 4), ("B", 5, 1), ("C", 1, 3)]))
    assert gantt(r) == [(0, 4, "A"), (4, 7, "C"), (7, 8, "B")]


def test_primer_proceso_no_es_el_mas_corto_si_llega_solo(sjf):
    # SJF no "espera" a que lleguen procesos más cortos.
    r = simular(sjf, crear([("Largo", 0, 20), ("Corto", 1, 1)]))
    assert r.orden_ejecucion == ["Largo", "Corto"]


def test_inanicion_del_proceso_largo(sjf):
    # Comportamiento esperado de SJF: los cortos que siguen llegando
    # adelantan al largo, que llegó antes que casi todos.
    r = simular(sjf, crear([("L", 1, 10), ("A", 0, 2), ("B", 2, 2),
                           ("C", 4, 2), ("D", 6, 2)]))
    assert r.orden_ejecucion == ["A", "B", "C", "D", "L"]
    assert tabla(r)["L"] == (8, 18, 17, 7, 7)


def test_un_solo_proceso_con_llegada_tardia(sjf):
    r = simular(sjf, crear([("A", 3, 2)]))
    assert gantt(r) == [(0, 3, None), (3, 5, "A")]
    assert resumen(r).utilizacion_cpu == pytest.approx(40.0)


def test_difiere_de_fcfs_cuando_corresponde(sjf):
    from core.algoritmos import FCFS
    procesos = crear([("A", 0, 8), ("B", 0, 1), ("C", 0, 2)])
    assert simular(FCFS(), procesos).orden_ejecucion == ["A", "B", "C"]
    assert simular(sjf, procesos).orden_ejecucion == ["B", "C", "A"]


def test_conjunto3_del_equipo(sjf, conjunto3):
    # casos/conjunto3.csv: en t=0 compiten P1(5) y P2(3); en t=3, P1 y P3.
    r = simular(sjf, conjunto3)
    assert gantt(r) == [(0, 3, "P2"), (3, 8, "P1"), (8, 15, "P3"),
                        (15, 17, None), (17, 19, "P4")]
    assert tabla(r) == {"P1": (3, 8, 8, 3, 3),
                        "P2": (0, 3, 3, 0, 0),
                        "P3": (8, 15, 13, 6, 6),
                        "P4": (17, 19, 2, 0, 0)}
    assert resumen(r).espera_promedio == pytest.approx(2.25)


def test_archivos_de_casos_dan_los_mismos_resultados():
    from tests.conftest import CASOS
    from utils.archivos import cargar_procesos
    r = simular(SJF(), cargar_procesos(CASOS / "conjunto2.csv"))
    assert resumen(r).espera_promedio == pytest.approx(6.6)
