# Manual de Usuario

## Simulador de Algoritmos de Planificación de CPU

## 1. Introducción

El simulador permite comparar el comportamiento de cuatro algoritmos de
planificación de CPU:

- FCFS (_First Come, First Served_).
- SJF (_Shortest Job First_), sin desalojo.
- Round Robin, con quantum configurable.
- Prioridades, con o sin desalojo.

La simulación utiliza un reloj discreto y no crea procesos ni hilos reales del
sistema operativo. Para cada conjunto de procesos calcula el tiempo de
finalización, retorno, espera y respuesta, además de las métricas promedio del
sistema.

## 2. Requisitos

- Python 3.11 o superior.
- Git para obtener y actualizar el proyecto.
- Entorno recomendado: Ubuntu 22.04 LTS o superior mediante WSL 2 en Windows.
- Dependencias indicadas en `requirements.txt` y `requirements-dev.txt`.

Los cálculos principales se encuentran dentro de `core/`. No requieren un
entorno gráfico.

## 3. Instalación

Desde la raíz del proyecto, cree y active un entorno virtual:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
```

En Windows, la activación puede hacerse desde PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

El proyecto también incluye automatización mediante `make`:

```bash
make install
```

## 4. Preparación de procesos

El archivo de entrada debe tener una fila por proceso. Los formatos admitidos son
CSV y JSON.

Ejemplo en CSV:

```csv
id,llegada,rafaga,prioridad
P1,0,8,3
P2,1,4,1
P3,2,9,2
P4,3,5,1
```

Campos:

- `id`: identificador único del proceso.
- `llegada`: instante en que el proceso entra al sistema.
- `rafaga`: tiempo total que necesita la CPU.
- `prioridad`: entero utilizado por el algoritmo de prioridades. Un número menor
  representa mayor prioridad.

El proyecto incluye estos conjuntos:

- `casos/conjunto1.csv`: procesos básicos.
- `casos/conjunto2.csv`: procesos con llegadas variadas.
- `casos/conjunto3.csv`: llegadas simultáneas y período de CPU ociosa.

Los identificadores deben ser únicos. Valores negativos, ráfagas menores o
iguales a cero y datos no enteros se consideran inválidos.

## 5. Ejecución

### Ejecución interactiva

```bash
python main.py
```

### Ejecución directa

```bash
python main.py --archivo casos/conjunto1.csv --algoritmo rr --quantum 4
```

Ejemplo con prioridad con desalojo:

```bash
python main.py --archivo casos/conjunto2.csv --algoritmo prioridad --desalojo
```

### Comparación de algoritmos

```bash
python main.py --archivo casos/conjunto2.csv --comparar
```

En el modo de comparación se ejecutan los algoritmos sobre el mismo conjunto
de procesos y se muestran sus diferencias en retorno, espera, respuesta y
utilización de CPU.

### Exportación

```bash
python main.py --archivo casos/conjunto2.csv --comparar --exportar salidas/reporte.json
```

La ruta indicada debe terminar en `.csv` o `.json`. El módulo de exportación
creará el formato correspondiente cuando esté disponible.

## 6. Interpretación de resultados

Las métricas principales son:

- **Tiempo de retorno:** instante de finalización menos instante de llegada.
- **Tiempo de espera:** tiempo de retorno menos tiempo de ráfaga.
- **Tiempo de respuesta:** primera ejecución menos instante de llegada.
- **Utilización de CPU:** tiempo ocupado dividido entre el tiempo total de la
  simulación, expresado en porcentaje.

En el diagrama de Gantt, cada tramo muestra el proceso ejecutado y su intervalo
de inicio y finalización. Los procesos o intervalos sin ejecución representan
tiempo ocioso de la CPU.

## 7. Pruebas

Para ejecutar la suite:

```bash
make test
# o
python -m pytest
```

Las pruebas principales verifican las estructuras de procesos, los algoritmos,
las métricas, la carga de archivos y los casos obligatorios.

## 8. Solución de problemas

### Python no reconoce el entorno virtual

Compruebe que el entorno esté activo. En Linux o WSL use:

```bash
source .venv/bin/activate
```

### El archivo no carga

Revise que:

- la extensión sea `.csv` o `.json`;
- el CSV tenga el encabezado `id,llegada,rafaga,prioridad`;
- todos los IDs sean únicos;
- las llegadas y ráfagas sean enteros válidos.

### El algoritmo no produce el resultado esperado

Ejecute primero el conjunto obligatorio correspondiente:

```bash
python main.py --archivo casos/conjunto1.csv --comparar
```

Verifique el resultado manualmente en una tabla de procesos y compare las
métricas esperadas documentadas en `casos/README.md`.

### Problemas visuales en la terminal

Use una terminal compatible con ANSI y colores. Si el diagrama parece
desalineado, amplíe el ancho de la ventana y desactive fuentes muy pequeñas.

## 9. Referencias internas

- [`README.md`](../../README.md): descripción general y estructura del proyecto.
- [`casos/README.md`](../../casos/README.md): conjuntos de prueba y resultados
  esperados.
- [`main.py`](../../main.py): argumentos disponibles en la interfaz.
