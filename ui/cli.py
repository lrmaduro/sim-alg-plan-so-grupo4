"""Interfaz de consola avanzada (CLI) del Simulador de Planificación de CPU.

Implementa los componentes de interfaz y visualización definidos en el enunciado
(sección 3.4) y el anteproyecto del Grupo 4 usando `rich`, `questionary` y
`plotext`:

- Panel de Control:
    * Modo directo mediante argumentos CLI (`main.py`).
    * Modo interactivo con menús (`questionary`) para cargar casos (CSV/JSON),
      crear/editar/eliminar procesos manualmente, generar procesos aleatorios,
      guardar conjuntos y configurar parámetros dinámicos (`quantum`, `desalojo`).
- Visualización de Resultados (`rich` + `plotext`):
    * Diagrama de Gantt textual con colores por proceso y marcas de tiempo.
    * Tablas de métricas por proceso (TAT, WT, RT) y métricas del sistema.
    * Trazado opcional de transiciones de estado paso a paso (`EventoEstado`).
    * Tabla y gráficos de barras comparativos entre algoritmos en terminal.
    * Conclusión automática del mejor algoritmo del caso.
- Exportación:
    * Guardado de reportes en CSV/JSON delegando en `utils.archivos`.
"""

from __future__ import annotations

from argparse import Namespace
from pathlib import Path
from typing import Sequence

import plotext as plt
import questionary
from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from core.algoritmos import ALGORITMOS, Algoritmo, Prioridad, RoundRobin
from core.metricas import (
    MetricasProceso,
    MetricasSistema,
    calcular_metricas,
    mejor_algoritmo,
)
from core.proceso import ErrorValidacion, Proceso
from core.scheduler import ResultadoSimulacion, simular
from utils.archivos import (
    cargar_procesos,
    exportar_reporte_csv,
    exportar_reporte_json,
    guardar_procesos,
)
from utils.generador import generar_procesos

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

_CARPETA_CASOS = Path(__file__).resolve().parent.parent / "casos"


# ---------------------------------------------------------------------------
# Helpers de métricas y algoritmos (con soporte seguro mientras haya módulos
# pendientes en NotImplementedError)
# ---------------------------------------------------------------------------

def _instanciar_algoritmo(
    clave: str,
    quantum: int = 4,
    desalojo: bool = False,
) -> Algoritmo:
    """Crea la instancia del algoritmo correspondiente a `clave`."""
    if clave == "rr":
        return RoundRobin(quantum=quantum)
    if clave == "prioridad":
        return Prioridad(desalojo=desalojo)
    clase = ALGORITMOS[clave]
    return clase()


def _etiqueta_algoritmo(algoritmo: Algoritmo) -> str:
    """Devuelve un nombre descriptivo incluyendo parámetros configurados."""
    if isinstance(algoritmo, RoundRobin):
        return f"Round Robin (q={algoritmo.quantum})"
    if isinstance(algoritmo, Prioridad):
        modo = "con desalojo" if algoritmo.desalojo else "sin desalojo"
        return f"Prioridades ({modo})"
    return algoritmo.nombre


def _obtener_metricas(resultado: ResultadoSimulacion) -> tuple[MetricasSistema, bool]:
    """Calcula las métricas usando `core.metricas`.

    Si `core.metricas.calcular_metricas` aún no está implementado, calcula un
    respaldo local siguiendo las fórmulas del enunciado para no bloquear la CLI.
    Devuelve `(metricas, usando_respaldo)`.
    """
    try:
        return calcular_metricas(resultado), False
    except NotImplementedError:
        por_proceso: list[MetricasProceso] = []
        for p in resultado.procesos:
            retorno = (p.fin or 0) - p.llegada
            espera = retorno - p.rafaga
            respuesta = (p.inicio if p.inicio is not None else p.llegada) - p.llegada
            por_proceso.append(
                MetricasProceso(
                    id=p.id,
                    retorno=retorno,
                    espera=espera,
                    respuesta=respuesta,
                )
            )

        n = len(por_proceso) or 1
        ret_prom = sum(m.retorno for m in por_proceso) / n
        esp_prom = sum(m.espera for m in por_proceso) / n
        res_prom = sum(m.respuesta for m in por_proceso) / n

        tiempo_total = resultado.gantt[-1].fin if resultado.gantt else 0
        tiempo_ocupado = sum(t.duracion for t in resultado.gantt if not t.ocioso)
        utilizacion = (tiempo_ocupado / tiempo_total * 100.0) if tiempo_total > 0 else 0.0

        metricas = MetricasSistema(
            algoritmo=resultado.algoritmo,
            por_proceso=por_proceso,
            retorno_promedio=ret_prom,
            espera_promedio=esp_prom,
            respuesta_promedio=res_prom,
            utilizacion_cpu=utilizacion,
        )
        return metricas, True


def _seleccionar_mejor(lista_metricas: list[MetricasSistema]) -> MetricasSistema:
    """Obtiene el mejor algoritmo delegando en `core.metricas.mejor_algoritmo`."""
    try:
        return mejor_algoritmo(lista_metricas)
    except NotImplementedError:
        return min(
            lista_metricas,
            key=lambda m: (m.espera_promedio, m.retorno_promedio, -m.utilizacion_cpu),
        )


def _exportar_reporte(metricas: list[MetricasSistema], ruta_str: str) -> None:
    """Exporta métricas a CSV o JSON según la extensión de `ruta_str`."""
    ruta = Path(ruta_str)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ext = ruta.suffix.lower()
    try:
        if ext == ".csv":
            exportar_reporte_csv(metricas, ruta)
        elif ext == ".json":
            exportar_reporte_json(metricas, ruta)
        else:
            consola.print(
                f"[red]Extensión no soportada '{ext}'. Use .csv o .json.[/red]"
            )
            return
        consola.print(f"[green]Reporte exportado correctamente en:[/green] {ruta}")
    except NotImplementedError as aviso:
        consola.print(f"[yellow]Exportación no disponible aún: {aviso}[/yellow]")
    except OSError as error:
        consola.print(f"[red]No se pudo escribir el archivo '{ruta}': {error}[/red]")


# ---------------------------------------------------------------------------
# Visualización con Rich y Plotext
# ---------------------------------------------------------------------------

def mostrar_procesos(procesos: Sequence[Proceso], titulo: str = "Procesos cargados") -> None:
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

    # Asignación determinista de color por ID de proceso.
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
        # Ancho proporcional a la duración, acotado para mantenerse legible.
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


def mostrar_comparativa(lista_metricas: list[MetricasSistema]) -> None:
    """Muestra tabla comparativa, gráfico de barras en terminal y mejor algoritmo."""
    if not lista_metricas:
        consola.print("[yellow]No hay resultados para comparar.[/yellow]")
        return

    mejor = _seleccionar_mejor(lista_metricas)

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

    # Gráficos comparativos en consola con plotext.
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
        # Si la terminal no soporta plotext (ej. stdout redirigido), no falla.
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


# ---------------------------------------------------------------------------
# Flujos de simulación (individual y comparativo)
# ---------------------------------------------------------------------------

def _correr_algoritmo(
    procesos: list[Proceso],
    clave: str,
    quantum: int = 4,
    desalojo: bool = False,
    mostrar_eventos: bool = False,
) -> tuple[ResultadoSimulacion, MetricasSistema] | None:
    """Ejecuta un algoritmo y muestra su resultado; maneja errores limpiamente."""
    try:
        algoritmo = _instanciar_algoritmo(clave, quantum=quantum, desalojo=desalojo)
        resultado = simular(algoritmo, procesos)
        resultado.algoritmo = _etiqueta_algoritmo(algoritmo)
    except NotImplementedError as aviso:
        consola.print(f"[yellow]Algoritmo '{clave}' aún no implementado: {aviso}[/yellow]")
        return None
    except (ErrorValidacion, ValueError) as error:
        consola.print(f"[red]Error en la simulación ({clave}): {error}[/red]")
        return None

    metricas, respaldo = _obtener_metricas(resultado)
    if respaldo:
        consola.print(
            "[dim yellow]Nota: usando cálculo temporal de métricas mientras "
            "se implementa core/metricas.py.[/dim yellow]"
        )
    mostrar_resultado_individual(resultado, metricas, mostrar_eventos=mostrar_eventos)
    return resultado, metricas


def _correr_comparativa(
    procesos: list[Proceso],
    quantum: int = 4,
    desalojo: bool = False,
) -> list[MetricasSistema]:
    """Ejecuta todos los algoritmos disponibles y muestra la comparativa."""
    lista_metricas: list[MetricasSistema] = []
    aviso_respaldo = False

    for clave in ("fcfs", "sjf", "rr", "prioridad"):
        try:
            algoritmo = _instanciar_algoritmo(clave, quantum=quantum, desalojo=desalojo)
            resultado = simular(algoritmo, procesos)
            resultado.algoritmo = _etiqueta_algoritmo(algoritmo)
        except NotImplementedError:
            consola.print(
                f"[dim yellow]Omitiendo '{clave}' (pendiente de implementar).[/dim yellow]"
            )
            continue
        except (ErrorValidacion, ValueError) as error:
            consola.print(f"[red]Error ejecutando '{clave}': {error}[/red]")
            continue

        metricas, respaldo = _obtener_metricas(resultado)
        aviso_respaldo = aviso_respaldo or respaldo
        mostrar_gantt(resultado)
        lista_metricas.append(metricas)

    if aviso_respaldo:
        consola.print(
            "[dim yellow]Nota: usando cálculo temporal de métricas mientras "
            "se implementa core/metricas.py.[/dim yellow]"
        )

    if lista_metricas:
        mostrar_comparativa(lista_metricas)
    return lista_metricas


# ---------------------------------------------------------------------------
# Modo Interactivo (Menú con Questionary)
# ---------------------------------------------------------------------------

def _pedir_entero(
    mensaje: str,
    por_defecto: str = "",
    minimo: int | None = None,
) -> int | None:
    """Solicita un entero validado al usuario; devuelve None si cancela."""
    def _validar(texto: str) -> bool | str:
        try:
            valor = int(texto.strip())
        except ValueError:
            return "Debe ingresar un número entero."
        if minimo is not None and valor < minimo:
            return f"El valor debe ser mayor o igual a {minimo}."
        return True

    respuesta = questionary.text(
        mensaje,
        default=por_defecto,
        validate=_validar,
    ).ask()
    if respuesta is None:
        return None
    return int(respuesta.strip())


def _menu_cargar_archivo() -> list[Proceso] | None:
    """Permite elegir uno de los casos predefinidos o escribir una ruta."""
    opciones: list[questionary.Choice] = []
    if _CARPETA_CASOS.is_dir():
        for archivo in sorted(_CARPETA_CASOS.glob("*.csv")):
            opciones.append(
                questionary.Choice(
                    title=f"Caso predefinido: {archivo.name}",
                    value=str(archivo),
                )
            )
    opciones.append(questionary.Choice(title="Ingresar ruta manual (.csv / .json)", value="__manual__"))
    opciones.append(questionary.Choice(title="Cancelar", value="__cancelar__"))

    seleccion = questionary.select(
        "¿Qué archivo deseas cargar?",
        choices=opciones,
        instruction="(Usa las flechas)",
    ).ask()
    if seleccion in (None, "__cancelar__"):
        return None

    ruta = seleccion
    if seleccion == "__manual__":
        ruta = questionary.text("Ruta del archivo (.csv o .json):").ask()
        if not ruta:
            return None

    try:
        procesos = cargar_procesos(ruta)
        consola.print(
            f"[green]Se cargaron {len(procesos)} procesos desde '{Path(ruta).name}'.[/green]"
        )
        return procesos
    except (FileNotFoundError, ValueError, ErrorValidacion) as error:
        consola.print(f"[red]Error al cargar archivo: {error}[/red]")
        return None


def _menu_gestionar_procesos(procesos: list[Proceso]) -> list[Proceso]:
    """Submenú para crear, editar o eliminar procesos manualmente."""
    while True:
        mostrar_procesos(procesos)
        accion = questionary.select(
            "Gestión manual de procesos:",
            instruction="(Usa las flechas)",
            choices=[
                "Agregar proceso",
                "Editar proceso",
                "Eliminar proceso",
                "Guardar conjunto en CSV",
                "Volver al menú principal",
            ],
        ).ask()

        if accion in (None, "Volver al menú principal"):
            return procesos

        if accion == "Agregar proceso":
            sugerido = f"P{len(procesos) + 1}"
            pid = questionary.text("ID del proceso:", default=sugerido).ask()
            if not pid:
                continue
            pid = pid.strip()
            if any(p.id == pid for p in procesos):
                consola.print(f"[red]Ya existe un proceso con ID '{pid}'.[/red]")
                continue
            llegada = _pedir_entero("Tiempo de llegada (>= 0):", "0", minimo=0)
            rafaga = _pedir_entero("Tiempo de ráfaga (>= 1):", "4", minimo=1)
            prioridad = _pedir_entero("Prioridad (menor número = mayor prioridad):", "1")
            if None in (llegada, rafaga, prioridad):
                continue
            try:
                procesos.append(
                    Proceso(id=pid, llegada=llegada, rafaga=rafaga, prioridad=prioridad)
                )
                consola.print(f"[green]Proceso '{pid}' agregado.[/green]")
            except ErrorValidacion as error:
                consola.print(f"[red]{error}[/red]")

        elif accion == "Editar proceso":
            if not procesos:
                consola.print("[yellow]No hay procesos para editar.[/yellow]")
                continue
            pid = questionary.select(
                "Selecciona el proceso a editar:",
                choices=[p.id for p in procesos],
                instruction="(Usa las flechas)",
            ).ask()
            if not pid:
                continue
            idx = next(i for i, p in enumerate(procesos) if p.id == pid)
            actual = procesos[idx]
            llegada = _pedir_entero("Nuevo tiempo de llegada:", str(actual.llegada), minimo=0)
            rafaga = _pedir_entero("Nueva ráfaga:", str(actual.rafaga), minimo=1)
            prioridad = _pedir_entero("Nueva prioridad:", str(actual.prioridad))
            if None in (llegada, rafaga, prioridad):
                continue
            try:
                procesos[idx] = Proceso(
                    id=actual.id,
                    llegada=llegada,
                    rafaga=rafaga,
                    prioridad=prioridad,
                )
                consola.print(f"[green]Proceso '{actual.id}' actualizado.[/green]")
            except ErrorValidacion as error:
                consola.print(f"[red]{error}[/red]")

        elif accion == "Eliminar proceso":
            if not procesos:
                consola.print("[yellow]No hay procesos para eliminar.[/yellow]")
                continue
            pid = questionary.select(
                "Selecciona el proceso a eliminar:",
                choices=[p.id for p in procesos],
                instruction="(Usa las flechas)",
            ).ask()
            if pid:
                procesos = [p for p in procesos if p.id != pid]
                consola.print(f"[green]Proceso '{pid}' eliminado.[/green]")

        elif accion == "Guardar conjunto en CSV":
            if not procesos:
                consola.print("[yellow]No hay procesos para guardar.[/yellow]")
                continue
            ruta = questionary.text(
                "Ruta de salida (.csv):",
                default="casos/mi_conjunto.csv",
            ).ask()
            if ruta:
                try:
                    Path(ruta).parent.mkdir(parents=True, exist_ok=True)
                    guardar_procesos(procesos, ruta)
                    consola.print(f"[green]Procesos guardados en '{ruta}'.[/green]")
                except OSError as error:
                    consola.print(f"[red]Error al guardar: {error}[/red]")


def _pausar() -> None:
    """Espera a que el usuario presione Enter antes de limpiar la pantalla."""
    consola.input("\n[dim]Presiona Enter para continuar...[/dim]")


def _mostrar_encabezado() -> None:
    """Limpia la terminal y dibuja el encabezado inicial del simulador."""
    consola.clear()
    consola.print(
        Panel(
            "[bold cyan]Simulador de Algoritmos de Planificación de CPU[/bold cyan]",
            border_style="cyan",
            expand=False,
        )
    )


def _menu_interactivo(quantum_inicial: int = 4, desalojo_inicial: bool = False) -> None:
    """Bucle principal del menú interactivo en consola."""
    procesos: list[Proceso] = []
    quantum = quantum_inicial
    desalojo = desalojo_inicial
    ultimas_metricas: list[MetricasSistema] = []

    _mostrar_encabezado()

    while True:
        estado = (
            f"Procesos cargados: {len(procesos)} | "
            f"Quantum RR: {quantum} | "
            f"Prioridades: {'con desalojo' if desalojo else 'sin desalojo'}"
        )
        consola.print(f"\n[dim]{estado}[/dim]\n")

        opcion = questionary.select(
            "Menú Principal:",
            instruction="(Usa las flechas)",
            choices=[
                "1. Cargar procesos desde archivo (CSV / JSON)",
                "2. Crear / editar / eliminar procesos manualmente",
                "3. Generar procesos aleatorios",
                "4. Ver procesos actuales",
                "5. Ejecutar un algoritmo de planificación",
                "6. Comparar todos los algoritmos",
                "7. Configurar parámetros (quantum / desalojo)",
                "8. Exportar último resultado (CSV / JSON)",
                "9. Salir",
            ],
        ).ask()

        if opcion is None or opcion.startswith("9."):
            consola.print("[cyan]Hasta luego.[/cyan]")
            break

        if opcion.startswith("1."):
            cargados = _menu_cargar_archivo()
            if cargados is not None:
                procesos = cargados
                mostrar_procesos(procesos)
                _pausar()

        elif opcion.startswith("2."):
            procesos = _menu_gestionar_procesos(procesos)

        elif opcion.startswith("3."):
            cantidad = _pedir_entero("Cantidad de procesos a generar:", "5", minimo=1)
            if cantidad is None:
                continue
            max_llegada = _pedir_entero("Tiempo máximo de llegada:", "10", minimo=0)
            max_rafaga = _pedir_entero("Ráfaga máxima:", "10", minimo=1)
            max_prioridad = _pedir_entero("Prioridad máxima:", "5", minimo=1)
            semilla_txt = questionary.text(
                "Semilla aleatoria (opcional, dejar vacío para azar):"
            ).ask()
            if None in (max_llegada, max_rafaga, max_prioridad):
                continue
            semilla: int | None = None
            if semilla_txt and semilla_txt.strip():
                try:
                    semilla = int(semilla_txt.strip())
                except ValueError:
                    consola.print("[yellow]Semilla inválida; usando aleatoria.[/yellow]")
            procesos = generar_procesos(
                cantidad=cantidad,
                max_llegada=max_llegada,
                max_rafaga=max_rafaga,
                max_prioridad=max_prioridad,
                semilla=semilla,
            )
            consola.print(f"[green]Se generaron {len(procesos)} procesos aleatorios.[/green]")
            mostrar_procesos(procesos)
            _pausar()

        elif opcion.startswith("4."):
            mostrar_procesos(procesos)
            _pausar()

        elif opcion.startswith("5."):
            if not procesos:
                consola.print("[yellow]Primero carga o crea procesos.[/yellow]")
                _pausar()
                continue
            clave = questionary.select(
                "Selecciona el algoritmo:",
                instruction="(Usa las flechas)",
                choices=[
                    questionary.Choice("FCFS (First Come, First Served)", "fcfs"),
                    questionary.Choice("SJF (Shortest Job First — no apropiativo)", "sjf"),
                    questionary.Choice(f"Round Robin (quantum={quantum})", "rr"),
                    questionary.Choice(
                        f"Prioridades ({'con' if desalojo else 'sin'} desalojo)",
                        "prioridad",
                    ),
                ],
            ).ask()
            if not clave:
                continue
            ver_eventos = questionary.confirm(
                "¿Mostrar también las transiciones de estado paso a paso?",
                default=False,
            ).ask()
            salida = _correr_algoritmo(
                procesos,
                clave,
                quantum=quantum,
                desalojo=desalojo,
                mostrar_eventos=bool(ver_eventos),
            )
            if salida is not None:
                ultimas_metricas = [salida[1]]
            _pausar()

        elif opcion.startswith("6."):
            if not procesos:
                consola.print("[yellow]Primero carga o crea procesos.[/yellow]")
                _pausar()
                continue
            ultimas_metricas = _correr_comparativa(
                procesos,
                quantum=quantum,
                desalojo=desalojo,
            )
            _pausar()

        elif opcion.startswith("7."):
            nuevo_q = _pedir_entero(
                "Quantum para Round Robin (ej. 2, 4, 6):",
                str(quantum),
                minimo=1,
            )
            if nuevo_q is not None:
                quantum = nuevo_q
            nuevo_desalojo = questionary.confirm(
                "¿Habilitar desalojo (preemptivo) en Prioridades?",
                default=desalojo,
            ).ask()
            if nuevo_desalojo is not None:
                desalojo = nuevo_desalojo
            consola.print(
                f"[green]Parámetros actualizados:[/green] quantum={quantum}, "
                f"desalojo={'Sí' if desalojo else 'No'}"
            )
            _pausar()

        elif opcion.startswith("8."):
            if not ultimas_metricas:
                consola.print(
                    "[yellow]Ejecuta primero una simulación o comparativa.[/yellow]"
                )
                _pausar()
                continue
            ruta = questionary.text(
                "Ruta de exportación (.csv o .json):",
                default="salidas/reporte.json",
            ).ask()
            if ruta:
                _exportar_reporte(ultimas_metricas, ruta)
                _pausar()


# ---------------------------------------------------------------------------
# Punto de entrada invocado desde main.py
# ---------------------------------------------------------------------------

def ejecutar_cli(args: Namespace) -> None:
    """Ejecuta el simulador en modo directo (con flags) o interactivo."""
    try:
        # Si no se especificó ni --algoritmo ni --comparar, abrir menú interactivo.
        if not args.algoritmo and not args.comparar:
            if args.archivo:
                consola.print(
                    "[yellow]Nota: especificaste --archivo sin --algoritmo ni "
                    "--comparar; abriendo menú interactivo.[/yellow]"
                )
            _menu_interactivo(
                quantum_inicial=args.quantum,
                desalojo_inicial=args.desalojo,
            )
            return

        if not args.archivo:
            consola.print(
                "[red]Error: debes indicar --archivo cuando usas "
                "--algoritmo o --comparar.[/red]"
            )
            return

        procesos = cargar_procesos(args.archivo)
        mostrar_procesos(procesos, titulo=f"Procesos ({Path(args.archivo).name})")

        if args.comparar:
            metricas = _correr_comparativa(
                procesos,
                quantum=args.quantum,
                desalojo=args.desalojo,
            )
        else:
            salida = _correr_algoritmo(
                procesos,
                args.algoritmo,
                quantum=args.quantum,
                desalojo=args.desalojo,
            )
            metricas = [salida[1]] if salida is not None else []

        if args.exportar and metricas:
            _exportar_reporte(metricas, args.exportar)

    except (FileNotFoundError, ValueError, ErrorValidacion) as error:
        consola.print(f"[red]Error: {error}[/red]")
    except KeyboardInterrupt:
        consola.print("\n[yellow]Simulación interrumpida por el usuario.[/yellow]")
