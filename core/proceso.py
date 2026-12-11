"""Estructura de un proceso simulado (PCB) y sus estados."""

from dataclasses import dataclass
from enum import Enum
from typing import Optional


class Estado(Enum):
    """Estados del ciclo de vida de un proceso (sección 3.2 del enunciado)."""

    NUEVO = "Nuevo"
    LISTO = "Listo"
    EJECUTANDO = "Ejecutando"
    TERMINADO = "Terminado"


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
        restante: unidades de ráfaga pendientes por ejecutar.
        inicio: instante de la primera vez que el proceso obtiene la CPU.
        fin: instante en que el proceso termina su ejecución.
    """

    id: str
    llegada: int
    rafaga: int
    prioridad: int = 0
    estado: Estado = Estado.NUEVO
    restante: int = -1
    inicio: Optional[int] = None
    fin: Optional[int] = None

    def __post_init__(self) -> None:
        if not self.id or not self.id.strip():
            raise ValueError("El proceso debe tener un ID no vacío.")
        self.id = self.id.strip()
        if self.llegada < 0:
            raise ValueError(f"{self.id}: el tiempo de llegada no puede ser negativo.")
        if self.rafaga <= 0:
            raise ValueError(f"{self.id}: la ráfaga debe ser mayor que 0.")
        if self.restante < 0:
            self.restante = self.rafaga
