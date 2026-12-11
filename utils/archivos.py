"""Carga, guardado de procesos y exportación de reportes en CSV y JSON.

CSV de procesos esperado (con encabezado): id,llegada,rafaga,prioridad
JSON de procesos esperado: lista de objetos con esas mismas claves.
"""

import csv
import json
from pathlib import Path

from core.metricas import MetricasSistema
from core.proceso import Proceso

CAMPOS = ["id", "llegada", "rafaga", "prioridad"]


def cargar_procesos(ruta: str | Path) -> list[Proceso]:
    """Lee un archivo .csv o .json y devuelve la lista de procesos validada."""
    ruta = Path(ruta)
    if ruta.suffix.lower() == ".json":
        filas = json.loads(ruta.read_text(encoding="utf-8"))
    elif ruta.suffix.lower() == ".csv":
        with ruta.open(newline="", encoding="utf-8") as archivo:
            filas = list(csv.DictReader(archivo))
    else:
        raise ValueError(f"Formato no soportado: {ruta.suffix} (use .csv o .json)")

    procesos = []
    for n, fila in enumerate(filas, start=1):
        try:
            procesos.append(
                Proceso(
                    id=str(fila["id"]).strip(),
                    llegada=int(fila["llegada"]),
                    rafaga=int(fila["rafaga"]),
                    prioridad=int(fila.get("prioridad") or 0),
                )
            )
        except (KeyError, ValueError) as error:
            raise ValueError(f"Fila {n} inválida en {ruta.name}: {error}") from error

    ids = [p.id for p in procesos]
    if len(ids) != len(set(ids)):
        raise ValueError(f"Hay IDs de proceso repetidos en {ruta.name}.")
    return procesos


def guardar_procesos(procesos: list[Proceso], ruta: str | Path) -> None:
    """Guarda los procesos en CSV (solo los datos de entrada)."""
    with Path(ruta).open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=CAMPOS)
        escritor.writeheader()
        for p in procesos:
            escritor.writerow(
                {
                    "id": p.id,
                    "llegada": p.llegada,
                    "rafaga": p.rafaga,
                    "prioridad": p.prioridad,
                }
            )


def exportar_reporte_csv(metricas: list[MetricasSistema], ruta: str | Path) -> None:
    """Exporta resultados y comparativa de métricas a un archivo CSV."""
    raise NotImplementedError("Pendiente: exportación de reportes (Luis Maduro)")


def exportar_reporte_json(metricas: list[MetricasSistema], ruta: str | Path) -> None:
    """Exporta resultados y comparativa de métricas a un archivo JSON."""
    raise NotImplementedError("Pendiente: exportación de reportes (Luis Maduro)")
