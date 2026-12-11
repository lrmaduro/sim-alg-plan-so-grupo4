"""Pruebas de los algoritmos de planificación contra resultados calculados a mano.

Se activan (quitando `@pytest.mark.skip`) a medida que se implementa cada algoritmo.
"""

import pytest

from core.algoritmos import FCFS, Prioridad, RoundRobin, SJF
from core.scheduler import simular
from tests.conftest import CASOS
from utils.archivos import cargar_procesos


@pytest.mark.skip(reason="FCFS pendiente de implementar")
def test_fcfs_conjunto1_tiempos_de_fin():
    resultado = simular(FCFS(), cargar_procesos(CASOS / "conjunto1.csv"))
    fines = {p.id: p.fin for p in resultado.procesos}
    assert fines == {"P1": 8, "P2": 12, "P3": 21, "P4": 26}


@pytest.mark.skip(reason="SJF pendiente de implementar")
def test_sjf_conjunto1_tiempos_de_fin():
    resultado = simular(SJF(), cargar_procesos(CASOS / "conjunto1.csv"))
    fines = {p.id: p.fin for p in resultado.procesos}
    assert fines == {"P1": 8, "P2": 12, "P4": 17, "P3": 26}


@pytest.mark.skip(reason="Round Robin pendiente de implementar")
def test_round_robin_conjunto1_quantum_4():
    resultado = simular(RoundRobin(quantum=4), cargar_procesos(CASOS / "conjunto1.csv"))
    assert len(resultado.procesos) == 4


@pytest.mark.skip(reason="Prioridades pendiente de implementar")
def test_prioridad_no_apropiativo_conjunto1():
    resultado = simular(Prioridad(desalojo=False), cargar_procesos(CASOS / "conjunto1.csv"))
    assert len(resultado.procesos) == 4
