"""
test_propiedades.py — Pruebas con miles de conjuntos aleatorios.

Comprueban que FCFS y SJF son correctos para CUALQUIER entrada válida, no
solo para los conjuntos del enunciado:

1. Comparación contra un simulador de referencia independiente que avanza
   unidad por unidad (tests/referencia.py).
2. FCFS contra su fórmula cerrada: inicio_i = max(llegada_i, fin_{i-1}).
3. SJF elige siempre la ráfaga mínima entre los procesos ya llegados.
4. Con llegadas simultáneas, SJF da el menor tiempo de espera promedio
   posible (se compara contra todas las permutaciones).
5. Conjuntos grandes (prueba de estrés).

Las semillas son fijas para que las pruebas sean reproducibles.
"""

from __future__ import annotations

import itertools
import random
import time

import pytest

from core.algoritmos import FCFS, SJF
from core.proceso import Proceso
from core.scheduler import simular
from tests.referencia import simular_referencia
from tests.utilidades import resumen, tiempos

# (cantidad de procesos, llegada máxima, ráfaga máxima)
PERFILES = [
    (1, 5, 5),       # un solo proceso
    (6, 3, 3),       # muchos empates de llegada y de ráfaga
    (10, 30, 8),     # caso general, con huecos de CPU ociosa
    (12, 80, 4),     # llegadas muy dispersas: mucha CPU ociosa
    (15, 0, 10),     # todos llegan en t = 0
]


def _conjunto_aleatorio(rng: random.Random, n_max: int, llegada_max: int,
                        rafaga_max: int) -> list[Proceso]:
    n = rng.randint(1, n_max)
    ids = [f"P{i}" for i in range(1, n + 1)]
    rng.shuffle(ids)  # el orden de registro no coincide con los nombres
    return [Proceso(pid, rng.randint(0, llegada_max),
                    rng.randint(1, rafaga_max)) for pid in ids]


def _casos(semilla: int, repeticiones: int):
    rng = random.Random(semilla)
    for perfil in PERFILES:
        for _ in range(repeticiones):
            yield _conjunto_aleatorio(rng, *perfil)


@pytest.mark.parametrize("clase, politica", [(FCFS, "fcfs"), (SJF, "sjf")])
def test_coincide_con_simulador_de_referencia(clase, politica):
    for procesos in _casos(semilla=2026, repeticiones=400):
        resultado = simular(clase(), procesos)
        obtenido = {m.id: (m.inicio, m.fin)
                    for m in tiempos(resultado).values()}
        esperado = simular_referencia(
            [(p.id, p.llegada, p.rafaga) for p in procesos], politica)
        assert obtenido == esperado, [(p.id, p.llegada, p.rafaga)
                                      for p in procesos]


def test_fcfs_cumple_su_formula_cerrada():
    for procesos in _casos(semilla=7, repeticiones=300):
        resultado = simular(FCFS(), procesos)
        orden = sorted(range(len(procesos)),
                       key=lambda i: (procesos[i].llegada, i))
        fin_anterior = 0
        for i in orden:
            p = procesos[i]
            m = tiempos(resultado)[p.id]
            inicio = max(p.llegada, fin_anterior)
            assert (m.inicio, m.fin) == (inicio, inicio + p.rafaga)
            fin_anterior = inicio + p.rafaga


def test_sjf_elige_siempre_la_rafaga_minima_disponible():
    for procesos in _casos(semilla=11, repeticiones=300):
        resultado = simular(SJF(), procesos)
        posicion = {p.id: i for i, p in enumerate(procesos)}
        inicio = {m.id: m.inicio for m in tiempos(resultado).values()}
        for p in procesos:
            t = inicio[p.id]
            # Candidatos: ya llegaron y aún no empezaban en t.
            candidatos = [q for q in procesos
                          if q.llegada <= t and inicio[q.id] >= t]
            mejor = min(candidatos, key=lambda q: (q.rafaga, q.llegada,
                                                   posicion[q.id]))
            assert mejor.id == p.id


def test_sjf_es_optimo_con_llegadas_simultaneas():
    rng = random.Random(3)
    for _ in range(150):
        n = rng.randint(1, 6)
        rafagas = [rng.randint(1, 9) for _ in range(n)]
        procesos = [Proceso(f"P{i}", 0, r) for i, r in enumerate(rafagas)]
        obtenido = resumen(simular(SJF(), procesos)).espera_promedio

        mejor = float("inf")
        for orden in itertools.permutations(rafagas):
            esperas, reloj = [], 0
            for r in orden:
                esperas.append(reloj)
                reloj += r
            mejor = min(mejor, sum(esperas) / n)
        assert obtenido == pytest.approx(mejor)


def test_sjf_nunca_espera_mas_que_fcfs_con_llegadas_simultaneas():
    rng = random.Random(5)
    for _ in range(300):
        procesos = [Proceso(f"P{i}", 0, rng.randint(1, 50))
                    for i in range(rng.randint(1, 20))]
        sjf = resumen(simular(SJF(), procesos)).espera_promedio
        fcfs = resumen(simular(FCFS(), procesos)).espera_promedio
        assert sjf <= fcfs + 1e-9


@pytest.mark.parametrize("clase", [FCFS, SJF])
def test_estres_conjunto_grande(clase):
    rng = random.Random(99)
    procesos = [Proceso(f"P{i}", rng.randint(0, 10**7),
                        rng.randint(1, 10**4)) for i in range(50_000)]
    inicio = time.perf_counter()
    resultado = simular(clase(), procesos)
    duracion = time.perf_counter() - inicio
    assert len(tiempos(resultado).values()) == 50_000
    assert resumen(resultado).tiempo_cpu_ocupada \
        == sum(p.rafaga for p in procesos)
    assert duracion < 20  # en la práctica tarda alrededor de un segundo
