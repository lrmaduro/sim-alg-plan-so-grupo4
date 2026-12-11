"""Punto de entrada CLI del Simulador de Planificación de CPU.

Ejemplos:
    python main.py                                                            # menú interactivo
    python main.py --archivo casos/conjunto1.csv --algoritmo rr --quantum 4   # corrida directa
    python main.py --archivo casos/conjunto2.csv --comparar                   # comparar todos
    python main.py --archivo casos/conjunto2.csv --comparar --exportar salidas/reporte.json
"""

import argparse

from core.algoritmos import ALGORITMOS


def crear_parser() -> argparse.ArgumentParser:
    """Define los argumentos de línea de comandos."""
    parser = argparse.ArgumentParser(
        description="Simulador de algoritmos de planificación de CPU (CLI)"
    )
    parser.add_argument(
        "--archivo",
        help="archivo CSV o JSON con los procesos a simular",
    )
    parser.add_argument(
        "--algoritmo",
        choices=sorted(ALGORITMOS),
        help="algoritmo a ejecutar (si se omite sin --comparar, abre el menú interactivo)",
    )
    parser.add_argument(
        "--quantum",
        type=int,
        default=4,
        help="quantum para Round Robin (entero > 0, por defecto 4)",
    )
    parser.add_argument(
        "--desalojo",
        action="store_true",
        help="habilita desalojo (preemptivo) en planificación por prioridades",
    )
    parser.add_argument(
        "--comparar",
        action="store_true",
        help="ejecuta y compara todos los algoritmos sobre el mismo conjunto",
    )
    parser.add_argument(
        "--exportar",
        help="ruta de salida (.csv o .json) para exportar el reporte de métricas",
    )
    return parser


def main() -> None:
    args = crear_parser().parse_args()
    from ui.cli import ejecutar_cli

    ejecutar_cli(args)


if __name__ == "__main__":
    main()
