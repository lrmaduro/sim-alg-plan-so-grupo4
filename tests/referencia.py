"""
referencia.py — Simulador de referencia, unidad por unidad, para pruebas.

Es una implementación independiente y deliberadamente "ingenua" de FCFS
y SJF no apropiativo: avanza el reloj de 1 en 1 y, cada vez que la CPU
está libre, recorre todos los procesos para elegir el siguiente. No
comparte código con el motor del simulador, así que sirve para validar
sus resultados con miles de conjuntos aleatorios.
"""

from __future__ import annotations


def simular_referencia(datos: list[tuple[str, int, int]],
                       politica: str) -> dict[str, tuple[int, int]]:
    """
    datos    : lista de (pid, llegada, rafaga) en orden de registro.
    politica : "fcfs" o "sjf".
    Devuelve : {pid: (inicio, finalizacion)}.
    """
    pendientes = [(pid, llegada, rafaga, orden)
                  for orden, (pid, llegada, rafaga) in enumerate(datos)]
    tiempos: dict[str, tuple[int, int]] = {}
    actual = None
    inicio = restante = 0
    t = 0
    while len(tiempos) < len(datos):
        if actual is None:
            disponibles = [p for p in pendientes if p[1] <= t]
            if disponibles:
                if politica == "fcfs":
                    actual = min(disponibles, key=lambda p: (p[1], p[3]))
                else:
                    actual = min(disponibles,
                                 key=lambda p: (p[2], p[1], p[3]))
                pendientes.remove(actual)
                inicio, restante = t, actual[2]
        # La unidad [t, t+1) transcurre.
        t += 1
        if actual is not None:
            restante -= 1
            if restante == 0:
                tiempos[actual[0]] = (inicio, t)
                actual = None
    return tiempos
