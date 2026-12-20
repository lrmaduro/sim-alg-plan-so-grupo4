"""Generador aleatorio de conjuntos de procesos para pruebas y demostraciones."""

from __future__ import annotations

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
    if max_llegada < 0:
        raise ValueError("La llegada máxima debe ser mayor o igual que 0.")
    if max_rafaga < 1:
        raise ValueError("La ráfaga máxima debe ser mayor o igual que 1.")
    if max_prioridad < 1:
        raise ValueError("La prioridad máxima debe ser mayor o igual que 1.")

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
