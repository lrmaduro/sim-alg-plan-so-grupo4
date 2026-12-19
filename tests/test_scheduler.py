"""Pruebas del motor de simulación (core/scheduler.py): estados, eventos,
aislamiento entre corridas, uso indebido del motor e invariantes."""

from __future__ import annotations

import pytest

from core.algoritmos import ALGORITMOS, FCFS, SJF
from core.algoritmos.base import Algoritmo
from core.proceso import ErrorTransicion, ErrorValidacion, Estado, Proceso
from core.scheduler import (ErrorSimulacion, ResultadoSimulacion, Simulacion,
                            Tramo, simular)
from tests.utilidades import crear, resumen, tiempos

E = Estado
NO_APROPIATIVOS = [FCFS, SJF]


# ---------------------------------------------------------------------------
# Estados y eventos
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("clase", NO_APROPIATIVOS)
def test_cada_proceso_recorre_los_cuatro_estados(clase, conjunto_bordes):
    r = simular(clase(), conjunto_bordes)
    for p in r.procesos:
        propios = [(e.tiempo, e.anterior, e.nuevo)
                   for e in r.eventos if e.id == p.id]
        assert propios == [(p.llegada, E.NUEVO, E.LISTO),
                           (p.inicio, E.LISTO, E.EJECUTANDO),
                           (p.fin, E.EJECUTANDO, E.TERMINADO)]
        assert p.estado is E.TERMINADO and p.restante == 0


@pytest.mark.parametrize("clase", NO_APROPIATIVOS)
def test_eventos_en_orden_cronologico(clase, conjunto2):
    r = simular(clase(), conjunto2)
    tiempos_eventos = [e.tiempo for e in r.eventos]
    assert tiempos_eventos == sorted(tiempos_eventos)
    assert len(r.eventos) == 3 * len(conjunto2)


def test_en_un_mismo_instante_primero_termina_y_luego_despacha(conjunto1):
    r = simular(FCFS(), conjunto1)
    en_8 = [(e.id, e.nuevo) for e in r.eventos if e.tiempo == 8]
    assert en_8 == [("P1", E.TERMINADO), ("P2", E.EJECUTANDO)]


# ---------------------------------------------------------------------------
# Aislamiento entre simulaciones
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("clase", NO_APROPIATIVOS)
def test_simular_no_modifica_los_procesos_originales(clase, conjunto1):
    antes = [repr(p) for p in conjunto1]
    simular(clase(), conjunto1)
    assert [repr(p) for p in conjunto1] == antes


def test_simulaciones_consecutivas_dan_lo_mismo(conjunto2):
    a = simular(FCFS(), conjunto2)
    simular(SJF(), conjunto2)
    b = simular(FCFS(), conjunto2)
    assert a == b


def test_acepta_procesos_ya_simulados_y_los_reinicia(conjunto1):
    r1 = simular(SJF(), conjunto1)
    r2 = simular(SJF(), r1.procesos)
    assert r1.gantt == r2.gantt


def test_el_resultado_conserva_el_orden_de_registro(conjunto_bordes):
    r = simular(SJF(), conjunto_bordes)
    assert [p.id for p in r.procesos] == [p.id for p in conjunto_bordes]
    assert r.algoritmo == "SJF"


def test_planificar_directo_tambien_funciona(conjunto1):
    # Sin simular(): trabaja sobre los objetos recibidos.
    r = FCFS().planificar(conjunto1)
    assert isinstance(r, ResultadoSimulacion)
    assert all(p.terminado for p in conjunto1)


# ---------------------------------------------------------------------------
# Validación de la entrada
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("entrada", [[], None, "P1", 42, Proceso("P1", 0, 1)])
@pytest.mark.parametrize("clase", NO_APROPIATIVOS)
def test_conjunto_invalido(clase, entrada):
    with pytest.raises(ErrorValidacion):
        simular(clase(), entrada)


def test_elemento_que_no_es_proceso():
    with pytest.raises(ErrorValidacion, match="#2"):
        simular(FCFS(), [Proceso("P1", 0, 1), ("P2", 0, 1)])


@pytest.mark.parametrize("ids", [("P1", "P1"), ("P1", "p1"), ("A", " A ")])
@pytest.mark.parametrize("clase", NO_APROPIATIVOS)
def test_ids_repetidos(clase, ids):
    with pytest.raises(ErrorValidacion, match="repetido"):
        simular(clase(), [Proceso(ids[0], 0, 1), Proceso(ids[1], 2, 1)])


def test_proceso_editado_se_revalida_y_el_original_no_se_toca():
    p = Proceso("P1", 0, 4)
    p.rafaga = 0
    with pytest.raises(ErrorValidacion):
        simular(FCFS(), [p])
    assert p.rafaga == 0


def test_errores_de_validacion_son_value_error():
    # utils/archivos.py y la CLI atrapan ValueError.
    with pytest.raises(ValueError):
        simular(SJF(), [])


# ---------------------------------------------------------------------------
# Uso indebido del motor (protección para RR y Prioridades)
# ---------------------------------------------------------------------------

def _sim(*filas) -> Simulacion:
    return Simulacion(crear(list(filas)))


def test_no_se_puede_despachar_con_la_cpu_ocupada():
    sim = _sim(("A", 0, 3), ("B", 0, 2))
    a, b = sim.admitir_llegadas()
    sim.despachar(a)
    with pytest.raises(ErrorSimulacion):
        sim.despachar(b)


def test_no_se_puede_ejecutar_sin_despachar():
    sim = _sim(("A", 0, 3))
    (a,) = sim.admitir_llegadas()
    with pytest.raises(ErrorSimulacion):
        sim.ejecutar(a)


def test_no_se_puede_despachar_antes_de_admitir():
    sim = _sim(("A", 0, 3))
    with pytest.raises(ErrorTransicion):
        sim.despachar(sim.procesos[0])


def test_no_se_puede_despachar_un_proceso_que_no_ha_llegado():
    sim = _sim(("A", 5, 3))
    with pytest.raises(ErrorSimulacion):
        sim.despachar(sim.procesos[0])


def test_espera_invalida():
    sim = _sim(("A", 0, 3))
    with pytest.raises(ErrorSimulacion):
        sim.esperar_hasta(0)
    (a,) = sim.admitir_llegadas()
    sim.despachar(a)
    with pytest.raises(ErrorSimulacion):
        sim.esperar_hasta(10)


def test_ejecucion_parcial_y_desalojo():
    sim = _sim(("A", 0, 5))
    (a,) = sim.admitir_llegadas()
    sim.despachar(a)
    assert sim.ejecutar(a, 2) == 2
    assert (a.estado, a.restante, sim.reloj) == (E.EJECUTANDO, 3, 2)
    sim.desalojar(a)
    assert a.estado is E.LISTO and sim.en_cpu is None
    sim.despachar(a)
    assert sim.ejecutar(a, 10) == 3
    assert a.estado is E.TERMINADO and a.fin == 5 and a.inicio == 0
    assert sim.gantt == [Tramo("A", 0, 5)]   # tramos contiguos unidos


@pytest.mark.parametrize("unidades", [0, -1, 1.5, True, "2"])
def test_unidades_de_ejecucion_invalidas(unidades):
    sim = _sim(("A", 0, 5))
    (a,) = sim.admitir_llegadas()
    sim.despachar(a)
    with pytest.raises(ErrorSimulacion):
        sim.ejecutar(a, unidades)


class _OlvidaUnProceso(Algoritmo):
    nombre = "Defectuoso"

    def planificar(self, procesos):
        sim = Simulacion(procesos)
        listos = sim.admitir_llegadas()
        sim.despachar(listos[0])
        sim.ejecutar(listos[0])
        return sim.resultado(self.nombre)


class _OciosoConProcesosListos(Algoritmo):
    nombre = "Defectuoso"

    def planificar(self, procesos):
        sim = Simulacion(procesos)
        (a,) = sim.admitir_llegadas()
        sim.esperar_hasta(3)
        sim.despachar(a)
        sim.ejecutar(a)
        return sim.resultado(self.nombre)


def test_los_invariantes_detectan_procesos_sin_atender():
    with pytest.raises(ErrorSimulacion, match="no terminó|sin atender"):
        simular(_OlvidaUnProceso(), crear([("A", 0, 1), ("B", 0, 1)]))


def test_los_invariantes_detectan_cpu_ociosa_con_trabajo():
    with pytest.raises(ErrorSimulacion, match="ociosa"):
        simular(_OciosoConProcesosListos(), crear([("A", 0, 2)]))


# ---------------------------------------------------------------------------
# Relaciones entre tiempos y registro de algoritmos
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("clase", NO_APROPIATIVOS)
def test_relaciones_entre_tiempos(clase, conjunto_bordes):
    r = simular(clase(), conjunto_bordes)
    for t in tiempos(r).values():
        assert t.espera == t.retorno - t.rafaga
        assert t.respuesta == t.espera   # sin desalojo coinciden
    s = resumen(r)
    ociosa = sum(t.duracion for t in r.gantt if t.ocioso)
    assert ociosa == s.tiempo_cpu_ociosa
    assert s.tiempo_cpu_ocupada == sum(p.rafaga for p in conjunto_bordes)


def test_fcfs_y_sjf_estan_registrados():
    assert ALGORITMOS["fcfs"] is FCFS and ALGORITMOS["sjf"] is SJF
    assert FCFS.nombre == "FCFS" and SJF.nombre == "SJF"
