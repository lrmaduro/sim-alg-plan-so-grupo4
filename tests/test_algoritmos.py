"""Pruebas de los algoritmos de planificación contra resultados calculados a mano."""

from core.algoritmos import FCFS, Prioridad, RoundRobin, SJF
from core.proceso import Proceso
from core.scheduler import simular
from tests.conftest import CASOS
from utils.archivos import cargar_procesos


def test_fcfs_conjunto1_tiempos_de_fin():
    resultado = simular(FCFS(), cargar_procesos(CASOS / "conjunto1.csv"))
    fines = {p.id: p.fin for p in resultado.procesos}
    assert fines == {"P1": 8, "P2": 12, "P3": 21, "P4": 26}


def test_sjf_conjunto1_tiempos_de_fin():
    resultado = simular(SJF(), cargar_procesos(CASOS / "conjunto1.csv"))
    fines = {p.id: p.fin for p in resultado.procesos}
    assert fines == {"P1": 8, "P2": 12, "P4": 17, "P3": 26}


def test_round_robin_conjunto1_quantum_4():
    resultado = simular(RoundRobin(quantum=4), cargar_procesos(CASOS / "conjunto1.csv"))
    assert len(resultado.procesos) == 4


def test_prioridad_no_apropiativo_conjunto1():
    resultado = simular(Prioridad(desalojo=False), cargar_procesos(CASOS / "conjunto1.csv"))
    assert len(resultado.procesos) == 4


def test_round_robin_admite_llegadas_durante_quantum_antes_de_reencolar():
    procesos = [
        Proceso("A", llegada=0, rafaga=5),
        Proceso("B", llegada=1, rafaga=1),
    ]

    resultado = simular(RoundRobin(quantum=3), procesos)

    assert [(t.inicio, t.fin, t.id) for t in resultado.gantt] == [
        (0, 3, "A"), (3, 4, "B"), (4, 6, "A"),
    ]


def test_prioridad_apropiativa_desaloja_al_llegar_una_prioridad_mayor():
    procesos = [
        Proceso("A", llegada=0, rafaga=6, prioridad=3),
        Proceso("B", llegada=2, rafaga=2, prioridad=1),
        Proceso("C", llegada=4, rafaga=1, prioridad=2),
    ]

    resultado = simular(Prioridad(desalojo=True), procesos)

    assert [(t.inicio, t.fin, t.id) for t in resultado.gantt] == [
        (0, 2, "A"), (2, 4, "B"), (4, 5, "C"), (5, 9, "A"),
    ]


def test_prioridad_no_apropiativa_no_interrumpe_el_proceso_actual():
    procesos = [
        Proceso("A", llegada=0, rafaga=5, prioridad=2),
        Proceso("B", llegada=1, rafaga=1, prioridad=1),
    ]

    resultado = simular(Prioridad(desalojo=False), procesos)

    assert [(t.inicio, t.fin, t.id) for t in resultado.gantt] == [
        (0, 5, "A"), (5, 6, "B"),
    ]
