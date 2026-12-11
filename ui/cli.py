"""Interfaz de consola (CLI) con rich, questionary y plotext.

Componentes previstos (sección 3.4 del enunciado y anteproyecto):
    - Menú interactivo (questionary): crear/editar/eliminar procesos, cargar desde
      CSV/JSON, generar procesos aleatorios, seleccionar algoritmo o comparación y
      configurar parámetros (quantum, desalojo).
    - Visualización (rich + plotext): tablas de métricas por proceso y del sistema,
      diagrama de Gantt textual con colores y marcas de tiempo, gráficos comparativos
      en terminal y conclusión automática del mejor algoritmo.
    - Exportación: guardar resultados y comparativas en CSV/JSON vía `utils.archivos`.
"""

from argparse import Namespace

from rich.console import Console

consola = Console()


def ejecutar_cli(args: Namespace) -> None:
    """Ejecuta el simulador en modo interactivo o directo según `args`."""
    consola.print("[bold cyan]Simulador de Algoritmos de Planificación de CPU[/bold cyan]")
    consola.print("[yellow]Interfaz CLI pendiente de implementar (Rodrigo Moraurt).[/yellow]")
