# Simulador de Algoritmos de Planificación de CPU

Proyecto de **Sistemas Operativos** (Ingeniería Informática, UCAB) — Unidad 4: Administración del Procesador.

El simulador implementa y compara cuatro algoritmos de planificación de CPU sobre un reloj discreto simulado (sin hilos reales), completamente desde consola (**CLI**):

| Algoritmo | Tipo |
|---|---|
| FCFS (*First Come, First Served*) | No apropiativo |
| SJF (*Shortest Job First*) | No apropiativo |
| Round Robin | Apropiativo, `quantum` configurable |
| Prioridades | Con o sin desalojo (`menor número = mayor prioridad`) |

Para cada corrida calcula las métricas por proceso (retorno, espera, respuesta) y del sistema (promedios y utilización de CPU), muestra el diagrama de Gantt y gráficos comparativos en consola, indica automáticamente cuál fue el mejor algoritmo del caso y permite exportar reportes en CSV/JSON.

## Requisitos

- Python 3.11 o superior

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
make run                                                                # menú interactivo en consola
python main.py                                                          # menú interactivo en consola
python main.py --archivo casos/conjunto1.csv --algoritmo rr --quantum 4 # ejecución directa
python main.py --archivo casos/conjunto2.csv --comparar                 # comparar todos los algoritmos
python main.py --archivo casos/conjunto2.csv --comparar --exportar salidas/reporte.json
```

## Pruebas y ejecutable

```bash
make test       # ejecuta pytest
make build      # genera el ejecutable CLI con PyInstaller en dist/
```

El ejecutable debe generarse en la misma plataforma donde se realizará la demo (PyInstaller no genera ejecutables cruzados).

## Estructura del Proyecto

```text
.
├── core/                    # Núcleo de simulación (solo librería estándar)
│   ├── proceso.py           # Proceso (PCB) y Estado (enum)
│   ├── scheduler.py         # Motor: Tramo, ResultadoSimulacion y simular()
│   ├── metricas.py          # Retorno, espera, respuesta, promedios, % CPU y mejor algoritmo
│   └── algoritmos/
│       ├── base.py          # Interfaz abstracta Algoritmo
│       ├── fcfs.py          # FCFS no apropiativo
│       ├── sjf.py           # SJF no apropiativo
│       ├── round_robin.py   # Round Robin con quantum configurable
│       └── prioridad.py     # Prioridades con o sin desalojo
├── ui/
│   └── cli.py               # Interfaz de consola (rich + questionary + plotext)
├── utils/
│   ├── archivos.py          # Carga/guardado de procesos y exportación de reportes (CSV/JSON)
│   └── generador.py         # Generador aleatorio reproducible de procesos
├── casos/                   # Conjuntos de prueba (1, 2 y propio)
├── tests/                   # Suite de pruebas con pytest
├── docs/                    # Manual de usuario (PDF) y presentación
├── main.py                  # Punto de entrada CLI
├── Makefile                 # install, run, test, build, clean
└── build.sh                 # Script de compilación sin make
```

## Formato de los archivos de procesos

CSV con encabezado:

```csv
id,llegada,rafaga,prioridad
P1,0,8,3
P2,1,4,1
```

La prioridad es un número entero; **un número menor indica mayor prioridad**.

## Fórmulas de Métricas

- **Tiempo de Retorno (TAT):** `Finalización - Llegada`
- **Tiempo de Espera (WT):** `Retorno - Ráfaga`
- **Tiempo de Respuesta (RT):** `Primera ejecución - Llegada`
- **Utilización de CPU (%):** `(Tiempo de CPU ocupada / Tiempo total) * 100`
