# Simulador de Algoritmos de Planificación de CPU

Proyecto de **Sistemas Operativos** (Facultad de Ingeniería, Escuela de Ingeniería Informática, UCAB) — Unidad 4: Administración del Procesador (Grupo 4).

El simulador implementa y compara cuatro algoritmos clásicos de planificación de CPU sobre un reloj discreto simulado (sin hilos reales), completamente desde consola (**CLI**):

| Algoritmo | Tipo | Estructura de datos |
|---|---|---|
| **FCFS** (*First Come, First Served*) | No apropiativo | `collections.deque` |
| **SJF** (*Shortest Job First*) | No apropiativo | `heapq` `(rafaga, llegada, orden)` |
| **Round Robin** | Apropiativo, `quantum` configurable (`> 0`) | `collections.deque` |
| **Prioridades** | Con o sin desalojo (`menor número = mayor prioridad`) | `heapq` `(prioridad, llegada, orden)` |

Para cada simulación calcula las métricas por proceso (retorno, espera, respuesta) y del sistema (promedios y utilización de CPU), muestra el diagrama de Gantt con bloques de CPU ociosa (`IDLE`), transiciones de estado paso a paso y gráficos comparativos en consola, identifica automáticamente el mejor algoritmo del caso y exporta reportes estructurados en **CSV** y **JSON** (sin valores nulos).

## Requisitos

- Python 3.11 o superior (probado con Python 3.13 / 3.15).

## Instalación

```bash
make install        # crea .venv e instala dependencias
# o sin make:
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
```

## Uso

```bash
# Menú interactivo en consola (carga CSV/JSON, CRUD manual, generador aleatorio, comparación y exportación)
make run
python main.py

# Ejecución directa de un algoritmo
python main.py --archivo casos/conjunto1.csv --algoritmo fcfs
python main.py --archivo casos/conjunto1.csv --algoritmo rr --quantum 2
python main.py --archivo casos/conjunto2.csv --algoritmo prioridad --desalojo

# Comparativa completa de los 4 algoritmos (con gráfico en terminal y conclusión automática)
python main.py --archivo casos/conjunto1.csv --comparar --quantum 4
python main.py --archivo casos/conjunto2.csv --comparar --desalojo

# Comparativa con exportación de reporte a CSV o JSON
python main.py --archivo casos/conjunto3.csv --comparar --exportar salidas/reporte.json
python main.py --archivo casos/conjunto3.csv --comparar --exportar salidas/reporte.csv
```

### Argumentos disponibles (`python main.py --help`)

| Flag | Descripción |
|---|---|
| `--archivo RUTA` | Archivo `.csv` o `.json` con los procesos a simular. |
| `--algoritmo {fcfs,sjf,rr,prioridad}` | Algoritmo individual a ejecutar (si se omite sin `--comparar`, abre el menú interactivo). |
| `--quantum N` | Tamaño de *quantum* para Round Robin (entero `> 0`, por defecto `4`). |
| `--desalojo` | Habilita desalojo (*preemptive*) en planificación por prioridades. |
| `--comparar` | Ejecuta y compara los 4 algoritmos sobre el mismo conjunto. |
| `--exportar RUTA` | Exporta los resultados y la comparativa a `.csv` o `.json`. |

## Pruebas y ejecutable

```bash
make test       # ejecuta toda la suite pytest (233 pruebas)
make build      # genera el ejecutable CLI con PyInstaller en dist/simulador-cpu
./build.sh      # alternativa sin make (instala, corre pytest y compila)
```

El ejecutable debe generarse en la misma plataforma donde se realizará la demo (`PyInstaller` no genera binarios cruzados).

## Estructura del Proyecto

```text
.
├── core/                    # Núcleo de simulación (solo librería estándar de Python)
│   ├── proceso.py           # Proceso (PCB), Estado (enum) y validaciones
│   ├── scheduler.py         # Motor: Simulacion, Tramo, EventoEstado, ResultadoSimulacion y simular()
│   ├── metricas.py          # MetricasProceso, MetricasSistema, calcular_metricas(), mejor_algoritmo() y generar_comparativa()
│   └── algoritmos/
│       ├── base.py          # Interfaz abstracta Algoritmo
│       ├── fcfs.py          # FCFS no apropiativo
│       ├── sjf.py           # SJF no apropiativo
│       ├── round_robin.py   # Round Robin apropiativo con quantum configurable
│       └── prioridad.py     # Prioridades con o sin desalojo
├── ui/
│   ├── cli.py               # Flujos CLI (argparse) y menús interactivos (questionary)
│   └── vistas.py            # Renderizado de tablas, diagrama de Gantt (rich) y gráficos (plotext)
├── utils/
│   ├── archivos.py          # Carga/guardado de procesos (CSV/JSON) y exportación de reportes sin nulos
│   └── generador.py         # Generador aleatorio reproducible de procesos (con semilla)
├── casos/                   # Conjuntos de prueba (1, 2 y 3) y tabla de resultados esperados
├── tests/                   # Suite automatizada en pytest (233 pruebas)
├── docs/                    # Manual de usuario (PDF/MD) y presentación (PDF)
├── main.py                  # Punto de entrada CLI
├── Makefile                 # install, run, test, build, clean
└── build.sh                 # Script de compilación sin make
```

## Formato de los archivos de procesos

### CSV (con encabezado)

```csv
id,llegada,rafaga,prioridad
P1,0,8,3
P2,1,4,1
```

### JSON (lista de objetos)

```json
[
  {"id": "P1", "llegada": 0, "rafaga": 8, "prioridad": 3},
  {"id": "P2", "llegada": 1, "rafaga": 4, "prioridad": 1}
]
```

La prioridad es un número entero opcional (por defecto `0`); **un número menor indica mayor prioridad** (`1 > 2 > 3`). Los IDs deben ser únicos sin distinguir mayúsculas (`P1` y `p1` se consideran repetidos).

## Fórmulas de Métricas y Criterio de Comparación

- **Tiempo de Retorno (TAT):** `Finalización - Llegada`
- **Tiempo de Espera (WT):** `Retorno - Ráfaga`
- **Tiempo de Respuesta (RT):** `Primera ejecución - Llegada`
- **Promedios del sistema:** `Suma de la métrica / Número de procesos`
- **Utilización de CPU (%):** `(Tiempo de CPU ocupada / Tiempo total) * 100`
- **Mejor algoritmo:** menor tiempo promedio de espera (`WT`); en caso de empate desempata por menor retorno promedio (`TAT`), luego menor respuesta promedio (`RT`) y finalmente mayor utilización de CPU.

## Equipo de Desarrollo (Grupo 4)

| Integrante | Rol |
|---|---|
| **Marcello Fasano** | Arquitecto del Kernel de Simulación |
| **Luis Maduro** | Ingeniero de Analítica del CPU |
| **Rodrigo Moraurt** | Diseñador de Experiencia en Consola |
| **Alan Ovalles** | Asegurador del Sistema (QA y Empaquetado) |
| **Pablo Morillo** | Estratega de Documentación Técnica |
