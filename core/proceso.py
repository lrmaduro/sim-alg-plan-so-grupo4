"""Estructura de un proceso simulado (PCB) y sus estados.

Contenido:
    - Estado: estados del ciclo de vida (sección 3.2 del enunciado).
    - TRANSICIONES_VALIDAS: diagrama de estados permitido.
    - Proceso: dataclass que representa el Bloque de Control de Proceso.
    - validar_conjunto_procesos(): validación de un conjunto completo.

Modelo de tiempo: unidades discretas (enteras), como en el enunciado
("ráfaga = 8 significa 8 unidades de tiempo de CPU"). Por eso llegada,
ráfaga y prioridad se validan como enteros:
    - llegada  >= 0
    - rafaga   >= 1
    - prioridad: cualquier entero (menor número = mayor prioridad)
Se aceptan valores escritos como texto ("8", " 8 ", "8.0") o como float
entero (8.0) y se normalizan a int. Valores como 2.5, -1, "abc", True o NaN
se rechazan con ErrorValidacion (subclase de ValueError), indicando el
proceso, el campo y el valor recibido.
"""

from __future__ import annotations

import numbers
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from enum import Enum
from typing import Iterable, Optional


# ---------------------------------------------------------------------------
# Excepciones
# ---------------------------------------------------------------------------

class ErrorValidacion(ValueError):
    """Datos de entrada inválidos (un proceso o un conjunto de procesos)."""


class ErrorTransicion(RuntimeError):
    """Cambio de estado que el diagrama de estados no permite."""


# ---------------------------------------------------------------------------
# Estados
# ---------------------------------------------------------------------------

class Estado(Enum):
    """Estados del ciclo de vida de un proceso (sección 3.2 del enunciado)."""

    NUEVO = "Nuevo"            # Creado; todavía no ha llegado al sistema.
    LISTO = "Listo"            # En la cola de listos, esperando la CPU.
    EJECUTANDO = "Ejecutando"  # Ocupando la CPU.
    TERMINADO = "Terminado"    # Completó toda su ráfaga.

    def __str__(self) -> str:
        return self.value


# EJECUTANDO -> LISTO es el desalojo (Round Robin y Prioridades con
# desalojo). FCFS y SJF nunca lo usan.
TRANSICIONES_VALIDAS: dict[Estado, frozenset[Estado]] = {
    Estado.NUEVO: frozenset({Estado.LISTO}),
    Estado.LISTO: frozenset({Estado.EJECUTANDO}),
    Estado.EJECUTANDO: frozenset({Estado.LISTO, Estado.TERMINADO}),
    Estado.TERMINADO: frozenset(),
}


# ---------------------------------------------------------------------------
# Conversión y validación de valores
# ---------------------------------------------------------------------------

def _como_entero(valor: object, campo: str, id_proceso: str,
                 minimo: int | None = None, es_tiempo: bool = True) -> int:
    """Convierte ``valor`` a int o lanza ErrorValidacion con un mensaje claro.

    Acepta int, float/Decimal con valor entero (8.0) y texto numérico
    ("8", " 8 ", "+8", "8.0"). Rechaza bool, decimales no enteros,
    NaN/infinito, texto no numérico y cualquier otro tipo.
    """
    etiqueta = f"Proceso '{id_proceso}': {campo}"

    if isinstance(valor, bool):  # bool es subclase de int en Python.
        raise ErrorValidacion(
            f"{etiqueta} debe ser un número entero, no un valor booleano "
            f"(valor recibido: {valor!r})."
        )

    if isinstance(valor, numbers.Integral):
        numero = int(valor)
    elif isinstance(valor, (numbers.Real, Decimal, str)):
        texto = valor.strip() if isinstance(valor, str) else str(valor)
        if texto == "":
            raise ErrorValidacion(f"Proceso '{id_proceso}': falta {campo}.")
        try:
            decimal = Decimal(texto)
        except InvalidOperation:
            raise ErrorValidacion(
                f"{etiqueta} debe ser un número entero "
                f"(valor recibido: {valor!r})."
            ) from None
        if not decimal.is_finite():
            raise ErrorValidacion(
                f"{etiqueta} debe ser un número finito "
                f"(valor recibido: {valor!r})."
            )
        if decimal != decimal.to_integral_value():
            motivo = (": el simulador usa unidades de tiempo discretas"
                      if es_tiempo else "")
            raise ErrorValidacion(
                f"{etiqueta} debe ser un número entero{motivo} "
                f"(valor recibido: {valor!r})."
            )
        numero = int(decimal)
    else:
        raise ErrorValidacion(
            f"{etiqueta} debe ser un número entero "
            f"(se recibió un dato de tipo {type(valor).__name__})."
        )

    if minimo is not None and numero < minimo:
        raise ErrorValidacion(
            f"{etiqueta} debe ser mayor o igual que {minimo} "
            f"(valor recibido: {numero})."
        )
    return numero


def _como_id(valor: object) -> str:
    """Normaliza el ID: texto no vacío y sin caracteres de control."""
    if isinstance(valor, bool) or not isinstance(valor, (str, int)):
        raise ErrorValidacion(
            "El ID del proceso debe ser un texto, por ejemplo 'P1' "
            f"(valor recibido: {valor!r})."
        )
    id_proceso = str(valor).strip()
    if not id_proceso:
        raise ErrorValidacion("El proceso debe tener un ID no vacío.")
    if not id_proceso.isprintable():
        raise ErrorValidacion(
            f"El ID del proceso {id_proceso!r} contiene caracteres no "
            "imprimibles."
        )
    return id_proceso


# ---------------------------------------------------------------------------
# PCB
# ---------------------------------------------------------------------------

@dataclass
class Proceso:
    """Bloque de Control de Proceso (PCB) simplificado para simulación de CPU.

    Atributos de entrada:
        id: identificador único del proceso (p. ej. "P1").
        llegada: instante en que el proceso llega al sistema (>= 0).
        rafaga: unidades de tiempo de CPU requeridas para terminar (> 0).
        prioridad: entero de prioridad (menor número = mayor prioridad).

    Atributos llenados durante la simulación:
        estado: estado actual en el ciclo de vida.
        restante: unidades de ráfaga pendientes por ejecutar
            (-1 al crear = igual a la ráfaga).
        inicio: instante de la primera vez que el proceso obtiene la CPU.
        fin: instante en que el proceso termina su ejecución.
        orden: posición de registro; el motor la asigna y solo se usa para
            desempatar de forma determinista (no se pasa al crear).

    Ejemplo:
        >>> Proceso("P1", llegada=0, rafaga=8, prioridad=3).estado
        <Estado.NUEVO: 'Nuevo'>
    """

    id: str
    llegada: int
    rafaga: int
    prioridad: int = 0
    estado: Estado = Estado.NUEVO
    restante: int = -1
    inicio: Optional[int] = None
    fin: Optional[int] = None
    orden: int = field(default=-1, init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        self.validar()
        if not isinstance(self.estado, Estado):
            raise ErrorValidacion(
                f"Proceso '{self.id}': el estado debe ser un valor de Estado "
                f"(valor recibido: {self.estado!r})."
            )
        if isinstance(self.restante, int) and not isinstance(
                self.restante, bool) and self.restante == -1:
            self.restante = self.rafaga
        else:
            self.restante = _como_entero(self.restante, "el tiempo restante",
                                         self.id, minimo=0)
            if self.restante > self.rafaga:
                raise ErrorValidacion(
                    f"Proceso '{self.id}': el tiempo restante no puede ser "
                    f"mayor que la ráfaga ({self.restante} > {self.rafaga})."
                )
        for campo in ("inicio", "fin"):
            valor = getattr(self, campo)
            if valor is not None:
                setattr(self, campo, _como_entero(
                    valor, f"el instante de {campo}", self.id, minimo=0))

    # -- Validación ---------------------------------------------------------

    def validar(self) -> None:
        """Valida y normaliza los datos de entrada (id, llegada, ráfaga,
        prioridad). Se llama al crear el proceso y antes de cada simulación,
        por si el proceso fue editado después de creado."""
        self.id = _como_id(self.id)
        self.llegada = _como_entero(self.llegada, "el tiempo de llegada",
                                    self.id, minimo=0)
        self.rafaga = _como_entero(self.rafaga, "la ráfaga de CPU",
                                   self.id, minimo=1)
        self.prioridad = _como_entero(self.prioridad, "la prioridad",
                                      self.id, es_tiempo=False)

    # -- Ciclo de vida ------------------------------------------------------

    def reiniciar(self) -> None:
        """Devuelve el PCB al estado inicial (NUEVO, sin ejecución previa)."""
        self.estado = Estado.NUEVO
        self.restante = self.rafaga
        self.inicio = None
        self.fin = None

    def cambiar_estado(self, nuevo: Estado) -> Estado:
        """Cambia el estado respetando TRANSICIONES_VALIDAS.

        Devuelve el estado anterior. Lanza ErrorTransicion si el cambio no
        está permitido (por ejemplo NUEVO -> EJECUTANDO).
        """
        anterior = self.estado
        if nuevo not in TRANSICIONES_VALIDAS[anterior]:
            raise ErrorTransicion(
                f"Proceso '{self.id}': transición no permitida "
                f"{anterior.value} -> {nuevo.value}."
            )
        self.estado = nuevo
        return anterior

    @property
    def terminado(self) -> bool:
        """True si el proceso ya completó toda su ráfaga."""
        return self.estado is Estado.TERMINADO


# ---------------------------------------------------------------------------
# Conjuntos de procesos
# ---------------------------------------------------------------------------

def como_lista_de_procesos(procesos: Iterable[Proceso]) -> list[Proceso]:
    """Convierte la entrada en una lista no vacía de Proceso (sin modificar
    los procesos). Lanza ErrorValidacion si la forma no es correcta."""
    if procesos is None:
        raise ErrorValidacion("No se recibió ningún conjunto de procesos.")
    if isinstance(procesos, (str, bytes, Proceso)):
        raise ErrorValidacion(
            "El conjunto de procesos debe ser una lista de procesos."
        )
    try:
        lista = list(procesos)
    except TypeError:
        raise ErrorValidacion(
            "El conjunto de procesos debe ser una lista de procesos."
        ) from None
    if not lista:
        raise ErrorValidacion(
            "El conjunto de procesos está vacío: agregue al menos un proceso."
        )
    for posicion, proceso in enumerate(lista, start=1):
        if not isinstance(proceso, Proceso):
            raise ErrorValidacion(
                f"El elemento #{posicion} no es un Proceso "
                f"(se recibió {type(proceso).__name__})."
            )
    return lista


def validar_conjunto_procesos(procesos: Iterable[Proceso]) -> list[Proceso]:
    """Valida un conjunto antes de simular: al menos un proceso, solo objetos
    Proceso, datos válidos e IDs únicos sin distinguir mayúsculas ("P1" y
    "p1" cuentan como repetidos). Devuelve la lista en el mismo orden."""
    lista = como_lista_de_procesos(procesos)
    vistos: dict[str, int] = {}
    for posicion, proceso in enumerate(lista, start=1):
        proceso.validar()
        clave = proceso.id.casefold()
        if clave in vistos:
            raise ErrorValidacion(
                f"El ID '{proceso.id}' está repetido (procesos #"
                f"{vistos[clave]} y #{posicion}). Cada proceso debe tener "
                "un ID único."
            )
        vistos[clave] = posicion
    return lista
