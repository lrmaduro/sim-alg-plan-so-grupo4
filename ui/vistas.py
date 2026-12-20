"""Componentes de visualización en consola (tablas, diagrama de Gantt y gráficos).

Separa la capa de presentación (`rich` + `plotext`) de la lógica de menús e
interacción definida en `ui/cli.py`, siguiendo la arquitectura modular sugerida
en el enunciado (sección 4.1: `results_display`).
"""

from __future__ import annotations

from typing import Sequence

import plotext as plt
from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from core.metricas import MetricasSistema
from core.proceso import Proceso
from core.scheduler import ResultadoSimulacion

consola = Console()

# Paleta de colores para diferenciar procesos en el diagrama de Gantt.
_PALETA_PROCESOS: tuple[str, ...] = (
    "cyan",
    "green",
    "magenta",
    "yellow",
    "blue",
    "bright_red",
    "bright_cyan",
    "bright_green",
    "bright_magenta",
    "bright_yellow",
)


def mostrar_procesos(
    procesos: Sequence[Proceso],
    titulo: str = "Procesos cargados",
) -> None:
    """Muestra en una tabla `rich` los procesos actualmente cargados."""
    if not procesos:
        consola.print("[yellow]No hay procesos cargados actualmente.[/yellow]")
        return

    tabla = Table(title=titulo, box=box.ROUNDED, header_style="bold cyan")
    tabla.add_column("ID", style="bold white", justify="center")
    tabla.add_column("Llegada", justify="right")
    tabla.add_column("Ráfaga (CPU)", justify="right")
    tabla.add_column("Prioridad (menor = mayor)", justify="right")

    for p in procesos:
        tabla.add_row(p.id, str(p.llegada), str(p.rafaga), str(p.prioridad))

    consola.print(tabla)


def mostrar_gantt(resultado: ResultadoSimulacion) -> None:
    """Renderiza el diagrama de Gantt textual con colores y marcas de tiempo."""
    if not resultado.gantt:
        consola.print("[yellow]Sin tramos para mostrar en el diagrama de Gantt.[/yellow]")
        return

    colores: dict[str, str] = {}
    for p in resultado.procesos:
        if p.id not in colores:
            colores[p.id] = _PALETA_PROCESOS[len(colores) % len(_PALETA_PROCESOS)]

    linea_superior = Text()
    linea_cuerpo = Text()
    linea_inferior = Text()
    linea_tiempos = Text()

    for idx, tramo in enumerate(resultado.gantt):
        etiqueta = "IDLE" if tramo.ocioso else str(tramo.id)
        ancho = max(len(etiqueta) + 2, min(tramo.duracion * 2, 16))
        estilo = "dim white" if tramo.ocioso else f"bold {colores.get(etiqueta, 'white')}"

        borde_izq = "┌" if idx == 0 else "┬"
        borde_inf_izq = "└" if idx == 0 else "┴"
        linea_superior.append(borde_izq + "─" * ancho, style="bright_black")
        linea_cuerpo.append("│", style="bright_black")
        linea_cuerpo.append(etiqueta.center(ancho), style=estilo)
        linea_inferior.append(borde_inf_izq + "─" * ancho, style="bright_black")

        marca = str(tramo.inicio)
        espacio = max(1, ancho + 1 - len(marca))
        linea_tiempos.append(marca + " " * espacio, style="bold white")

    linea_superior.append("┐", style="bright_black")
    linea_cuerpo.append("│", style="bright_black")
    linea_inferior.append("┘", style="bright_black")
    linea_tiempos.append(str(resultado.gantt[-1].fin), style="bold white")

    cuerpo_panel = Text.assemble(
        linea_superior, "\n",
        linea_cuerpo, "\n",
        linea_inferior, "\n",
        linea_tiempos,
    )
    consola.print(
        Panel(
            cuerpo_panel,
            title=f"[bold cyan]Diagrama de Gantt — {resultado.algoritmo}[/bold cyan]",
            border_style="cyan",
            expand=False,
        )
    )


def mostrar_resultado_individual(
    resultado: ResultadoSimulacion,
    metricas: MetricasSistema,
    mostrar_eventos: bool = False,
) -> None:
    """Muestra el diagrama de Gantt, la tabla por proceso y el resumen del sistema."""
    mostrar_gantt(resultado)

    mapa_metricas = {m.id: m for m in metricas.por_proceso}
    tabla = Table(
        title=f"Métricas por Proceso — {resultado.algoritmo}",
        box=box.ROUNDED,
        header_style="bold cyan",
    )
    tabla.add_column("ID", style="bold white", justify="center")
    tabla.add_column("Llegada", justify="right")
    tabla.add_column("Ráfaga", justify="right")
    tabla.add_column("Prioridad", justify="right")
    tabla.add_column("Inicio", justify="right")
    tabla.add_column("Fin", justify="right")
    tabla.add_column("Retorno (TAT)", justify="right", style="cyan")
    tabla.add_column("Espera (WT)", justify="right", style="yellow")
    tabla.add_column("Respuesta (RT)", justify="right", style="green")

    for p in resultado.procesos:
        m = mapa_metricas[p.id]
        tabla.add_row(
            p.id,
            str(p.llegada),
            str(p.rafaga),
            str(p.prioridad),
            str(p.inicio),
            str(p.fin),
            str(m.retorno),
            str(m.espera),
            str(m.respuesta),
        )
    consola.print(tabla)

    resumen = (
        f"[bold]Retorno promedio (TAT):[/bold] [cyan]{metricas.retorno_promedio:.2f}[/cyan]   "
        f"[bold]Espera promedio (WT):[/bold] [yellow]{metricas.espera_promedio:.2f}[/yellow]   "
        f"[bold]Respuesta promedio (RT):[/bold] [green]{metricas.respuesta_promedio:.2f}[/green]   "
        f"[bold]Utilización de CPU:[/bold] [magenta]{metricas.utilizacion_cpu:.2f}%[/magenta]"
    )
    consola.print(
        Panel(resumen, title="Resumen del Sistema", border_style="green", expand=False)
    )

    if mostrar_eventos and resultado.eventos:
        tabla_ev = Table(
            title="Transiciones de Estado (paso a paso)",
            box=box.SIMPLE,
            header_style="bold white",
        )
        tabla_ev.add_column("t", justify="right", style="cyan")
        tabla_ev.add_column("Proceso", justify="center", style="bold")
        tabla_ev.add_column("Transición")
        for ev in resultado.eventos:
            tabla_ev.add_row(
                str(ev.tiempo),
                ev.id,
                f"{ev.anterior.value} → {ev.nuevo.value}",
            )
        consola.print(tabla_ev)


def mostrar_comparativa(
    lista_metricas: list[MetricasSistema],
    mejor: MetricasSistema,
) -> None:
    """Muestra tabla comparativa, gráfico de barras en terminal y conclusión."""
    if not lista_metricas:
        consola.print("[yellow]No hay resultados para comparar.[/yellow]")
        return

    tabla = Table(
        title="Comparativa de Algoritmos de Planificación",
        box=box.DOUBLE_EDGE,
        header_style="bold cyan",
    )
    tabla.add_column("Algoritmo", style="bold white")
    tabla.add_column("Retorno prom. (TAT)", justify="right")
    tabla.add_column("Espera prom. (WT)", justify="right")
    tabla.add_column("Respuesta prom. (RT)", justify="right")
    tabla.add_column("Utilización CPU (%)", justify="right")
    tabla.add_column("Evaluación", justify="center")

    for m in lista_metricas:
        es_mejor = m.algoritmo == mejor.algoritmo
        marca = "[bold green]★ Mejor[/bold green]" if es_mejor else ""
        estilo_fila = "bold green" if es_mejor else ""
        tabla.add_row(
            m.algoritmo,
            f"{m.retorno_promedio:.2f}",
            f"{m.espera_promedio:.2f}",
            f"{m.respuesta_promedio:.2f}",
            f"{m.utilizacion_cpu:.2f}%",
            marca,
            style=estilo_fila,
        )

    consola.print(tabla)

    etiquetas = [m.algoritmo for m in lista_metricas]
    esperas = [round(m.espera_promedio, 2) for m in lista_metricas]
    retornos = [round(m.retorno_promedio, 2) for m in lista_metricas]

    try:
        plt.clear_figure()
        plt.theme("dark")
        plt.plotsize(72, 16)
        plt.multiple_bar(
            etiquetas,
            [esperas, retornos],
            label=["Espera prom. (WT)", "Retorno prom. (TAT)"],
        )
        plt.title("Comparación de Tiempos Promedio por Algoritmo")
        plt.ylabel("Unidades de tiempo")
        plt.show()
    except Exception:
        pass

    conclusion = (
        f"El mejor algoritmo para este conjunto de procesos es "
        f"[bold green]{mejor.algoritmo}[/bold green], con un tiempo de espera "
        f"promedio de [bold]{mejor.espera_promedio:.2f}[/bold], tiempo de retorno "
        f"promedio de [bold]{mejor.retorno_promedio:.2f}[/bold] y utilización de "
        f"CPU de [bold]{mejor.utilizacion_cpu:.2f}%[/bold]."
    )
    consola.print(
        Panel(
            conclusion,
            title="[bold green]Conclusión[/bold green]",
            border_style="green",
            expand=False,
        )
    )
