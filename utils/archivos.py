"""Carga, guardado de procesos y exportación de reportes en CSV y JSON.

Formatos de entrada de procesos:
    - CSV (con encabezado): ``id,llegada,rafaga,prioridad``
    - JSON: lista de objetos con esas mismas claves.

Formatos de exportación de reportes:
    - CSV: tabla normalizada (sin celdas vacías ni nulas) con métricas por
      proceso (``tipo="proceso"``), fila resumen del sistema por algoritmo
      (``tipo="resumen"``), utilización de CPU e indicador ``es_mejor``.
    - JSON: objeto estructurado (sin valores ``null``) con resumen del mejor
      algoritmo, tabla comparativa ordenada y detalle por proceso de cada
      algoritmo evaluado.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Sequence

from core.metricas import (
    MetricasSistema,
    generar_comparativa,
    mejor_algoritmo,
)
from core.proceso import Proceso, validar_conjunto_procesos

CAMPOS = ["id", "llegada", "rafaga", "prioridad"]

CAMPOS_REPORTE_CSV = [
    "tipo",
    "algoritmo",
    "proceso_id",
    "retorno",
    "espera",
    "respuesta",
    "retorno_promedio",
    "espera_promedio",
    "respuesta_promedio",
    "utilizacion_cpu",
    "es_mejor",
]


def cargar_procesos(ruta: str | Path) -> list[Proceso]:
    """Lee un archivo .csv o .json y devuelve la lista de procesos validada."""
    ruta = Path(ruta)
    extension = ruta.suffix.lower()

    if extension == ".json":
        try:
            contenido = json.loads(ruta.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise ValueError(
                f"JSON inválido en {ruta.name}: {error}"
            ) from error
        if not isinstance(contenido, list):
            raise ValueError(
                f"El archivo {ruta.name} debe contener una lista de procesos."
            )
        filas = contenido
    elif extension == ".csv":
        with ruta.open(newline="", encoding="utf-8") as archivo:
            lector = csv.DictReader(archivo)
            if not lector.fieldnames:
                raise ValueError(
                    f"El archivo {ruta.name} está vacío o sin encabezado."
                )
            filas = list(lector)
    else:
        raise ValueError(
            f"Formato no soportado: {ruta.suffix} (use .csv o .json)"
        )

    if not filas:
        raise ValueError(
            f"El archivo {ruta.name} no contiene ningún proceso."
        )

    procesos: list[Proceso] = []
    for n, fila in enumerate(filas, start=1):
        if not isinstance(fila, dict):
            raise ValueError(
                f"Fila {n} inválida en {ruta.name}: se esperaba un objeto."
            )
        try:
            prioridad_raw = fila.get("prioridad")
            if prioridad_raw is None or (
                isinstance(prioridad_raw, str) and prioridad_raw.strip() == ""
            ):
                prioridad_raw = 0
            procesos.append(
                Proceso(
                    id=fila["id"],
                    llegada=fila["llegada"],
                    rafaga=fila["rafaga"],
                    prioridad=prioridad_raw,
                )
            )
        except (KeyError, ValueError, TypeError) as error:
            raise ValueError(
                f"Fila {n} inválida en {ruta.name}: {error}"
            ) from error

    return validar_conjunto_procesos(procesos)


def guardar_procesos(procesos: Sequence[Proceso], ruta: str | Path) -> None:
    """Guarda los procesos en CSV (solo los datos de entrada)."""
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with ruta.open("w", newline="", encoding="utf-8") as archivo:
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


def _validar_metricas_reporte(
    metricas: Sequence[MetricasSistema],
) -> tuple[list[MetricasSistema], MetricasSistema]:
    """Valida la lista de métricas a exportar y devuelve ``(lista, ganador)``."""
    lista = list(metricas)
    ganador = mejor_algoritmo(lista)
    for item in lista:
        if not item.por_proceso:
            raise ValueError(
                f"El resultado de '{item.algoritmo}' no contiene métricas por proceso."
            )
    return lista, ganador


def exportar_reporte_csv(
    metricas: Sequence[MetricasSistema],
    ruta: str | Path,
) -> None:
    """Exporta resultados y comparativa de métricas a un archivo CSV sin nulos.

    Para cada algoritmo escribe:
        1. Una fila ``tipo="proceso"`` por cada proceso con TAT, WT y RT
           junto a los promedios, utilización de CPU y marca ``es_mejor``.
        2. Una fila ``tipo="resumen"`` (``proceso_id="SISTEMA"``) con los
           valores promedio del algoritmo para facilitar el filtrado tabular.
    """
    lista, ganador = _validar_metricas_reporte(metricas)
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)

    with ruta.open("w", newline="", encoding="utf-8") as archivo:
        escritor = csv.DictWriter(archivo, fieldnames=CAMPOS_REPORTE_CSV)
        escritor.writeheader()

        for item in lista:
            etiqueta_mejor = "Si" if item is ganador else "No"
            ret_prom = round(item.retorno_promedio, 4)
            esp_prom = round(item.espera_promedio, 4)
            res_prom = round(item.respuesta_promedio, 4)
            uso_cpu = round(item.utilizacion_cpu, 4)

            for mp in item.por_proceso:
                escritor.writerow(
                    {
                        "tipo": "proceso",
                        "algoritmo": item.algoritmo,
                        "proceso_id": mp.id,
                        "retorno": mp.retorno,
                        "espera": mp.espera,
                        "respuesta": mp.respuesta,
                        "retorno_promedio": ret_prom,
                        "espera_promedio": esp_prom,
                        "respuesta_promedio": res_prom,
                        "utilizacion_cpu": uso_cpu,
                        "es_mejor": etiqueta_mejor,
                    }
                )

            escritor.writerow(
                {
                    "tipo": "resumen",
                    "algoritmo": item.algoritmo,
                    "proceso_id": "SISTEMA",
                    "retorno": ret_prom,
                    "espera": esp_prom,
                    "respuesta": res_prom,
                    "retorno_promedio": ret_prom,
                    "espera_promedio": esp_prom,
                    "respuesta_promedio": res_prom,
                    "utilizacion_cpu": uso_cpu,
                    "es_mejor": etiqueta_mejor,
                }
            )


def exportar_reporte_json(
    metricas: Sequence[MetricasSistema],
    ruta: str | Path,
) -> None:
    """Exporta resultados y comparativa de métricas a un archivo JSON sin nulos.

    Incluye:
        - ``total_algoritmos``: cantidad de algoritmos evaluados.
        - ``mejor_algoritmo``: métricas del algoritmo ganador.
        - ``comparativa``: ranking ordenado de mejor a peor algoritmo.
        - ``resultados``: detalle completo por algoritmo y por proceso.
    """
    lista, ganador = _validar_metricas_reporte(metricas)
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)

    reporte = {
        "total_algoritmos": len(lista),
        "mejor_algoritmo": {
            "algoritmo": ganador.algoritmo,
            "retorno_promedio": round(ganador.retorno_promedio, 4),
            "espera_promedio": round(ganador.espera_promedio, 4),
            "respuesta_promedio": round(ganador.respuesta_promedio, 4),
            "utilizacion_cpu": round(ganador.utilizacion_cpu, 4),
        },
        "comparativa": generar_comparativa(lista),
        "resultados": [
            {
                "algoritmo": item.algoritmo,
                "es_mejor": item is ganador,
                "resumen": {
                    "retorno_promedio": round(item.retorno_promedio, 4),
                    "espera_promedio": round(item.espera_promedio, 4),
                    "respuesta_promedio": round(item.respuesta_promedio, 4),
                    "utilizacion_cpu": round(item.utilizacion_cpu, 4),
                },
                "por_proceso": [
                    {
                        "id": mp.id,
                        "retorno": mp.retorno,
                        "espera": mp.espera,
                        "respuesta": mp.respuesta,
                    }
                    for mp in item.por_proceso
                ],
            }
            for item in lista
        ],
    }

    ruta.write_text(
        json.dumps(reporte, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
