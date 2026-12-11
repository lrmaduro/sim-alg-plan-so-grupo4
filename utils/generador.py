"""Generador aleatorio de conjuntos de procesos para pruebas y demostraciones."""

import random

from core.proceso import Proceso


def generar_procesos(
    cantidad: int,
    max_llegada: int = 10,
    max_rafaga: int = 10,
    max_prioridad: int = 5,
    semilla: int | None = None,
) -> list[Proceso]:
    """Genera `cantidad` procesos con valores aleatorios (reproducibles con `semilla`)."""
    if cantidad <= 0:
        raise ValueError("La cantidad de procesos debe ser mayor que 0.")
    azar = random.Random(semilla)
    return [
        Proceso(
            id=f"P{i}",
            llegada=azar.randint(0, max_llegada),
            rafaga=azar.randint(1, max_rafaga),
            prioridad=azar.randint(1, max_prioridad),
        )
        for i in range(1, cantidad + 1)
    ]
