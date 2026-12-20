"""Interfaz de consola (CLI) y menús interactivos del Simulador de CPU.

Coordina el modo directo (argumentos de `main.py`) y el modo interactivo
(`questionary`), delegando toda la visualización (tablas, diagrama de Gantt y
gráficos) a `ui/vistas.py`.
"""

from __future__ import annotations

from argparse import Namespace
from pathlib import Path

import questionary
from rich.panel import Panel

from core.algoritmos import ALGORITMOS, Algoritmo, Prioridad, RoundRobin
from core.metricas import (
    MetricasProceso,
    MetricasSistema,
    calcular_metricas,
    mejor_algoritmo,
)
from core.proceso import ErrorValidacion, Proceso
from core.scheduler import ResultadoSimulacion, simular
from ui.vistas import (
    consola,
    mostrar_comparativa,
    mostrar_gantt,
    mostrar_procesos,
    mostrar_resultado_individual,
)
from utils.archivos import (
    cargar_procesos,
    exportar_reporte_csv,
    exportar_reporte_json,
    guardar_procesos,
)
from utils.generador import generar_procesos

_CARPETA_CASOS = Path(__file__).resolve().parent.parent / "casos"


# ---------------------------------------------------------------------------
# Helpers de algoritmos, métricas y exportación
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
    return ALGORITMOS[clave]()


def _etiqueta_algoritmo(algoritmo: Algoritmo) -> str:
    """Devuelve un nombre descriptivo incluyendo parámetros configurados."""
    if isinstance(algoritmo, RoundRobin):
        return f"Round Robin (q={algoritmo.quantum})"
    if isinstance(algoritmo, Prioridad):
        modo = "con desalojo" if algoritmo.desalojo else "sin desalojo"
        return f"Prioridades ({modo})"
    return algoritmo.nombre


def _obtener_metricas(resultado: ResultadoSimulacion) -> tuple[MetricasSistema, bool]:
    """Calcula las métricas vía `core.metricas`, con respaldo temporal si falta."""
    try:
        return calcular_metricas(resultado), False
    except NotImplementedError:
        por_proceso = [
            MetricasProceso(
                id=p.id,
                retorno=(p.fin or 0) - p.llegada,
                espera=((p.fin or 0) - p.llegada) - p.rafaga,
                respuesta=(p.inicio if p.inicio is not None else p.llegada) - p.llegada,
            )
            for p in resultado.procesos
        ]
        n = len(por_proceso) or 1
        tiempo_total = resultado.gantt[-1].fin if resultado.gantt else 0
        tiempo_ocupado = sum(t.duracion for t in resultado.gantt if not t.ocioso)
        utilizacion = (tiempo_ocupado / tiempo_total * 100.0) if tiempo_total > 0 else 0.0

        return (
            MetricasSistema(
                algoritmo=resultado.algoritmo,
                por_proceso=por_proceso,
                retorno_promedio=sum(m.retorno for m in por_proceso) / n,
                espera_promedio=sum(m.espera for m in por_proceso) / n,
                respuesta_promedio=sum(m.respuesta for m in por_proceso) / n,
                utilizacion_cpu=utilizacion,
            ),
            True,
        )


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
            consola.print(f"[red]Extensión no soportada '{ext}'. Use .csv o .json.[/red]")
            return
        consola.print(f"[green]Reporte exportado correctamente en:[/green] {ruta}")
    except NotImplementedError as aviso:
        consola.print(f"[yellow]Exportación no disponible aún: {aviso}[/yellow]")
    except OSError as error:
        consola.print(f"[red]No se pudo escribir el archivo '{ruta}': {error}[/red]")


# ---------------------------------------------------------------------------
# Flujos de simulación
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
            consola.print(f"[dim yellow]Omitiendo '{clave}' (pendiente de implementar).[/dim yellow]")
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
        mostrar_comparativa(lista_metricas, _seleccionar_mejor(lista_metricas))
    return lista_metricas


# ---------------------------------------------------------------------------
# Menús interactivos (Questionary)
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

    respuesta = questionary.text(mensaje, default=por_defecto, validate=_validar).ask()
    return int(respuesta.strip()) if respuesta is not None else None


def _menu_cargar_archivo() -> list[Proceso] | None:
    """Permite elegir un caso predefinido o escribir una ruta manual."""
    opciones: list[questionary.Choice] = []
    if _CARPETA_CASOS.is_dir():
        for archivo in sorted(_CARPETA_CASOS.glob("*.csv")):
            opciones.append(
                questionary.Choice(f"Caso predefinido: {archivo.name}", str(archivo))
            )
    opciones.append(questionary.Choice("Ingresar ruta manual (.csv / .json)", "__manual__"))
    opciones.append(questionary.Choice("Cancelar", "__cancelar__"))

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
    """Submenú para crear, editar, eliminar y guardar procesos manualmente."""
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
            pid = questionary.text("ID del proceso:", default=f"P{len(procesos) + 1}").ask()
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
                procesos.append(Proceso(id=pid, llegada=llegada, rafaga=rafaga, prioridad=prioridad))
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
                procesos[idx] = Proceso(id=actual.id, llegada=llegada, rafaga=rafaga, prioridad=prioridad)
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
            ruta = questionary.text("Ruta de salida (.csv):", default="casos/mi_conjunto.csv").ask()
            if ruta:
                try:
                    Path(ruta).parent.mkdir(parents=True, exist_ok=True)
                    guardar_procesos(procesos, ruta)
                    consola.print(f"[green]Procesos guardados en '{ruta}'.[/green]")
                except OSError as error:
                    consola.print(f"[red]Error al guardar: {error}[/red]")


def _pausar() -> None:
    """Espera a que el usuario presione Enter antes de volver al menú."""
    consola.input("\n[dim]Presiona Enter para continuar...[/dim]")


def _menu_interactivo(quantum_inicial: int = 4, desalojo_inicial: bool = False) -> None:
    """Bucle principal del menú interactivo en consola."""
    procesos: list[Proceso] = []
    quantum = quantum_inicial
    desalojo = desalojo_inicial
    ultimas_metricas: list[MetricasSistema] = []

    consola.clear()
    consola.print(
        Panel(
            "[bold cyan]Simulador de Algoritmos de Planificación de CPU[/bold cyan]",
            border_style="cyan",
            expand=False,
        )
    )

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
                consola.print("[yellow]Ejecuta primero una simulación o comparativa.[/yellow]")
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
