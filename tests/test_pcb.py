"""
test_pcb.py — Pruebas del Bloque de Control de Procesos (core/process.py).

Solo importa core.process, así que se puede ejecutar con el PCB solo, sin
el motor ni los algoritmos:

    python -m pytest tests/test_pcb.py -v

Cubre: creación y valores iniciales, normalización y rechazo de datos,
mensajes de error, diagrama de estados (todas las transiciones válidas e
inválidas), reinicio, revalidación tras editar y validación de conjuntos.
"""

from __future__ import annotations

import copy
from decimal import Decimal

import pytest

from core.proceso import (TRANSICIONES_VALIDAS, ErrorTransicion,
                          ErrorValidacion, Estado, Proceso,
                          como_lista_de_procesos, validar_conjunto_procesos)

E = Estado


# ---------------------------------------------------------------------------
# 1. Creación y valores iniciales
# ---------------------------------------------------------------------------

def test_creacion_con_todos_los_campos():
    p = Proceso("P1", llegada=0, rafaga=8, prioridad=3)
    assert (p.id, p.llegada, p.rafaga, p.prioridad) == ("P1", 0, 8, 3)


def test_valores_iniciales_de_ejecucion():
    p = Proceso("P1", 2, 5)
    assert p.estado is E.NUEVO
    assert p.restante == 5
    assert p.inicio is None
    assert p.fin is None
    assert p.orden == -1
    assert p.terminado is False


def test_prioridad_por_defecto_es_cero():
    assert Proceso("P1", 0, 1).prioridad == 0


def test_campos_de_ejecucion_se_pueden_dar_al_crear():
    # Contrato del repositorio: un PCB ya simulado se puede reconstruir.
    p = Proceso("P1", 0, 4, 1, E.TERMINADO, restante=0, inicio=0, fin=4)
    assert (p.estado, p.restante, p.inicio, p.fin) == (E.TERMINADO, 0, 0, 4)


@pytest.mark.parametrize("kwargs", [
    {"estado": "Listo"}, {"restante": 9}, {"restante": -2},
    {"inicio": -1}, {"fin": 2.5},
])
def test_campos_de_ejecucion_invalidos(kwargs):
    with pytest.raises(ErrorValidacion):
        Proceso("P1", 0, 4, **kwargs)


def test_orden_no_se_pasa_al_crear():
    with pytest.raises(TypeError):
        Proceso("P1", 0, 1, orden=3)


def test_orden_no_aparece_en_repr_ni_en_comparaciones():
    a, b = Proceso("P1", 0, 4, 2), Proceso("P1", 0, 4, 2)
    a.orden, b.orden = 0, 7
    assert a == b
    assert "orden" not in repr(a)


def test_copia_profunda_es_independiente():
    original = Proceso("P1", 0, 4)
    copia = copy.deepcopy(original)
    copia.cambiar_estado(E.LISTO)
    copia.restante = 1
    assert original.estado is E.NUEVO and original.restante == 4


# ---------------------------------------------------------------------------
# 2. Normalización de valores aceptados
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("valor", [8, "8", " 8 ", "+8", 8.0, "8.0", "8e0",
                                   Decimal("8")])
def test_numeros_validos_se_convierten_a_int(valor):
    p = Proceso("P1", valor, valor, valor)
    for campo in (p.llegada, p.rafaga, p.prioridad):
        assert campo == 8 and type(campo) is int


def test_limites_validos():
    p = Proceso("P1", 0, 1)               # llegada mínima y ráfaga mínima
    assert (p.llegada, p.rafaga) == (0, 1)
    assert Proceso("P1", 10**12, 10**9).rafaga == 10**9


def test_prioridad_acepta_negativos():
    assert Proceso("P1", 0, 1, -20).prioridad == -20


def test_id_se_limpia_y_acepta_numeros():
    assert Proceso("  P1  ", 0, 1).id == "P1"
    assert Proceso(7, 0, 1).id == "7"


# ---------------------------------------------------------------------------
# 3. Rechazo de valores inválidos y mensajes
# ---------------------------------------------------------------------------

INVALIDOS_NUMERICOS = [2.5, "2.5", "abc", "", "  ", None, True, False,
                       float("nan"), float("inf"), "inf", [8], {}]


@pytest.mark.parametrize("valor", INVALIDOS_NUMERICOS + [-1])
def test_llegada_invalida(valor):
    with pytest.raises(ErrorValidacion):
        Proceso("P1", valor, 3)


@pytest.mark.parametrize("valor", INVALIDOS_NUMERICOS + [0, -3])
def test_rafaga_invalida(valor):
    with pytest.raises(ErrorValidacion):
        Proceso("P1", 0, valor)


@pytest.mark.parametrize("valor", INVALIDOS_NUMERICOS)
def test_prioridad_invalida(valor):
    with pytest.raises(ErrorValidacion):
        Proceso("P1", 0, 3, valor)


@pytest.mark.parametrize("pid", ["", "   ", None, True, "P\n1", "P\t1",
                                 3.5, ["P1"]])
def test_id_invalido(pid):
    with pytest.raises(ErrorValidacion):
        Proceso(pid, 0, 3)


@pytest.mark.parametrize("args, fragmentos", [
    (("P7", 0, 2.5), ["P7", "ráfaga", "entero", "2.5"]),
    (("P7", 0, 0), ["P7", "ráfaga", "mayor o igual que 1"]),
    (("P7", -1, 3), ["P7", "llegada", "mayor o igual que 0"]),
    (("P7", 0, True), ["booleano"]),
    (("P7", 0, float("nan")), ["finito"]),
    (("P7", 0, ""), ["falta la ráfaga"]),
    (("P7", 0, 3, 1.5), ["prioridad", "entero", "1.5"]),
    (("", 0, 3), ["ID", "vacío"]),
])
def test_mensajes_de_error_informativos(args, fragmentos):
    with pytest.raises(ErrorValidacion) as info:
        Proceso(*args)
    for fragmento in fragmentos:
        assert fragmento in str(info.value)


def test_mensaje_de_prioridad_no_habla_de_tiempo():
    with pytest.raises(ErrorValidacion) as info:
        Proceso("P1", 0, 3, 1.5)
    assert "tiempo" not in str(info.value)


def test_error_de_validacion_es_un_value_error():
    # Así cualquier interfaz puede atraparlo con "except ValueError".
    assert issubclass(ErrorValidacion, ValueError)


# ---------------------------------------------------------------------------
# 4. Diagrama de estados
# ---------------------------------------------------------------------------

def test_diagrama_de_estados_es_el_esperado():
    assert TRANSICIONES_VALIDAS == {
        E.NUEVO: {E.LISTO},
        E.LISTO: {E.EJECUTANDO},
        E.EJECUTANDO: {E.LISTO, E.TERMINADO},
        E.TERMINADO: set(),
    }


def test_nombres_de_los_estados():
    assert [str(e) for e in E] == ["Nuevo", "Listo", "Ejecutando",
                                   "Terminado"]


def test_ciclo_completo_sin_desalojo():
    p = Proceso("P1", 0, 3)
    assert p.cambiar_estado(E.LISTO) is E.NUEVO          # devuelve el anterior
    assert p.cambiar_estado(E.EJECUTANDO) is E.LISTO
    assert p.cambiar_estado(E.TERMINADO) is E.EJECUTANDO
    assert p.estado is E.TERMINADO and p.terminado


def test_ciclo_con_desalojo():
    p = Proceso("P1", 0, 3)
    for estado in (E.LISTO, E.EJECUTANDO, E.LISTO, E.EJECUTANDO,
                   E.TERMINADO):
        p.cambiar_estado(estado)
    assert p.terminado


def _llevar_a(estado: Estado) -> Proceso:
    camino = {E.NUEVO: [], E.LISTO: [E.LISTO],
              E.EJECUTANDO: [E.LISTO, E.EJECUTANDO],
              E.TERMINADO: [E.LISTO, E.EJECUTANDO, E.TERMINADO]}
    p = Proceso("P1", 0, 3)
    for paso in camino[estado]:
        p.cambiar_estado(paso)
    return p


TRANSICIONES_PROHIBIDAS = [(origen, destino)
                           for origen in E for destino in E
                           if destino not in TRANSICIONES_VALIDAS[origen]]


@pytest.mark.parametrize("origen, destino", TRANSICIONES_PROHIBIDAS,
                         ids=lambda e: e.value)
def test_transiciones_prohibidas(origen, destino):
    p = _llevar_a(origen)
    with pytest.raises(ErrorTransicion, match="no permitida"):
        p.cambiar_estado(destino)
    assert p.estado is origen          # el estado no cambia


def test_hay_doce_transiciones_prohibidas():
    # 16 combinaciones posibles - 4 permitidas = 12 prohibidas.
    assert len(TRANSICIONES_PROHIBIDAS) == 12


# ---------------------------------------------------------------------------
# 5. Reinicio y revalidación
# ---------------------------------------------------------------------------

def test_reiniciar_devuelve_el_estado_inicial():
    p = _llevar_a(E.TERMINADO)
    p.restante, p.inicio, p.fin = 0, 4, 7
    p.reiniciar()
    assert (p.estado, p.restante, p.inicio,
            p.fin) == (E.NUEVO, 3, None, None)


def test_validar_normaliza_una_edicion_valida():
    p = Proceso("P1", 0, 4)
    p.rafaga = "6"
    p.validar()
    assert p.rafaga == 6


def test_validar_rechaza_una_edicion_invalida():
    p = Proceso("P1", 0, 4)
    p.llegada = -2
    with pytest.raises(ErrorValidacion):
        p.validar()


# ---------------------------------------------------------------------------
# 6. Validación de conjuntos de procesos
# ---------------------------------------------------------------------------

def test_conjunto_valido_conserva_el_orden():
    procesos = [Proceso("B", 0, 1), Proceso("A", 0, 1), Proceso("C", 0, 1)]
    assert validar_conjunto_procesos(procesos) == procesos


def test_conjunto_acepta_cualquier_iterable():
    generador = (Proceso(f"P{i}", 0, 1) for i in range(3))
    assert len(validar_conjunto_procesos(generador)) == 3


@pytest.mark.parametrize("entrada, fragmento", [
    ([], "vacío"),
    (None, "No se recibió"),
    ("P1", "lista"),
    (42, "lista"),
    (Proceso("P1", 0, 1), "lista"),
    ([Proceso("P1", 0, 1), ("P2", 0, 1)], "#2"),
])
def test_conjunto_invalido(entrada, fragmento):
    with pytest.raises(ErrorValidacion, match=fragmento):
        validar_conjunto_procesos(entrada)


@pytest.mark.parametrize("ids", [("P1", "P1"), ("P1", "p1"), ("A", " A ")])
def test_ids_repetidos(ids):
    procesos = [Proceso(ids[0], 0, 1), Proceso(ids[1], 2, 1)]
    with pytest.raises(ErrorValidacion, match="repetido"):
        validar_conjunto_procesos(procesos)


def test_conjunto_revalida_procesos_editados():
    p = Proceso("P1", 0, 4)
    p.rafaga = 0
    with pytest.raises(ErrorValidacion, match="ráfaga"):
        validar_conjunto_procesos([p])


def test_como_lista_no_modifica_los_procesos():
    p = Proceso("P1", 0, 4)
    p.rafaga = "6"                      # edición pendiente de normalizar
    como_lista_de_procesos([p])
    assert p.rafaga == "6"              # solo revisa la forma de la entrada
