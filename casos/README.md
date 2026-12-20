# Casos de Prueba

| Archivo | Contenido |
|---|---|
| `conjunto1.csv` | Conjunto 1 obligatorio: procesos básicos (enunciado sección 5.1). |
| `conjunto2.csv` | Conjunto 2 obligatorio: procesos variados (enunciado sección 5.1). |
| `conjunto3.csv` | Conjunto 3 propio: llegadas simultáneas en `t=0` y hueco de CPU ociosa (`t=15..17`) para probar casos borde. |

**Convención de prioridad:** número menor = mayor prioridad (`1 > 2 > 3`).

## Resultados esperados (verificados a mano y por `pytest`)

Verificados por `tests/test_fcfs.py`, `tests/test_sjf.py`, `tests/test_algoritmos.py` y `tests/test_metricas.py`. El reloj empieza en `t=0`; "ociosa" representa un intervalo de CPU sin procesos listos (`Tramo(None, inicio, fin)`).

### Conjunto 1 (`conjunto1.csv`: `P1(0,8,3)`, `P2(1,4,1)`, `P3(2,9,4)`, `P4(3,5,2)`)

| Algoritmo | Diagrama de Gantt | Retorno prom. | Espera prom. | Respuesta prom. | Utilización CPU |
|---|---|---:|---:|---:|---:|
| FCFS | P1 0–8 · P2 8–12 · P3 12–21 · P4 21–26 | 15.25 | 8.75 | 8.75 | 100.00 % |
| SJF | P1 0–8 · P2 8–12 · P4 12–17 · P3 17–26 | 14.25 | 7.75 | 7.75 | 100.00 % |
| Round Robin (`q=4`) | P1 0–4 · P2 4–8 · P3 8–12 · P4 12–16 · P1 16–20 · P3 20–24 · P4 24–25 · P3 25–26 | 18.25 | 11.75 | 4.50 | 100.00 % |
| Round Robin (`q=2`) | P1 0–2 · P2 2–4 · P3 4–6 · P1 6–8 · P4 8–10 · P2 10–12 · P3 12–14 · P1 14–16 · P4 16–18 · P3 18–20 · P1 20–22 · P4 22–23 · P3 23–26 | 19.25 | 12.75 | 2.00 | 100.00 % |
| Prioridades (sin desalojo) | P1 0–8 · P2 8–12 · P4 12–17 · P3 17–26 | 14.25 | 7.75 | 7.75 | 100.00 % |
| Prioridades (con desalojo) | P1 0–1 · P2 1–5 · P4 5–10 · P1 10–17 · P3 17–26 | 13.00 | 6.50 | 4.25 | 100.00 % |

- **Mejor algoritmo (menor espera promedio):** `SJF` (sin desalojo, empatado con Prioridades sin desalojo) y `Prioridades (con desalojo)` al habilitar desalojo.

### Conjunto 2 (`conjunto2.csv`: `P1(0,10,2)`, `P2(2,3,1)`, `P3(4,6,3)`, `P4(6,1,1)`, `P5(8,4,2)`)

| Algoritmo | Diagrama de Gantt | Retorno prom. | Espera prom. | Respuesta prom. | Utilización CPU |
|---|---|---:|---:|---:|---:|
| FCFS | P1 0–10 · P2 10–13 · P3 13–19 · P4 19–20 · P5 20–24 | 13.20 | 8.40 | 8.40 | 100.00 % |
| SJF | P1 0–10 · P4 10–11 · P2 11–14 · P5 14–18 · P3 18–24 | 11.40 | 6.60 | 6.60 | 100.00 % |
| Round Robin (`q=4`) | P1 0–4 · P2 4–7 · P3 7–11 · P1 11–15 · P4 15–16 · P5 16–20 · P3 20–22 · P1 22–24 | 13.80 | 9.00 | 4.40 | 100.00 % |
| Round Robin (`q=2`) | P1 0–2 · P2 2–4 · P1 4–6 · P3 6–8 · P2 8–9 · P4 9–10 · P1 10–12 · P5 12–14 · P3 14–16 · P1 16–18 · P5 18–20 · P3 20–22 · P1 22–24 | 13.00 | 8.20 | 1.80 | 100.00 % |
| Prioridades (sin desalojo) | P1 0–10 · P2 10–13 · P4 13–14 · P5 14–18 · P3 18–24 | 11.80 | 7.00 | 7.00 | 100.00 % |
| Prioridades (con desalojo) | P1 0–2 · P2 2–5 · P1 5–6 · P4 6–7 · P1 7–14 · P5 14–18 · P3 18–24 | 9.60 | 4.80 | 4.00 | 100.00 % |

- **Mejor algoritmo (menor espera promedio):** `SJF` (sin desalojo) y `Prioridades (con desalojo)` al habilitar desalojo.

### Conjunto 3 (`conjunto3.csv`: `P1(0,5,2)`, `P2(0,3,1)`, `P3(2,7,3)`, `P4(17,2,1)`)

| Algoritmo | Diagrama de Gantt | Retorno prom. | Espera prom. | Respuesta prom. | Utilización CPU |
|---|---|---:|---:|---:|---:|
| FCFS | P1 0–5 · P2 5–8 · P3 8–15 · ociosa 15–17 · P4 17–19 | 7.00 | 2.75 | 2.75 | 89.47 % |
| SJF | P2 0–3 · P1 3–8 · P3 8–15 · ociosa 15–17 · P4 17–19 | 6.50 | 2.25 | 2.25 | 89.47 % |
| Round Robin (`q=4`) | P1 0–4 · P2 4–7 · P3 7–11 · P1 11–12 · P3 12–15 · ociosa 15–17 · P4 17–19 | 8.50 | 4.25 | 2.25 | 89.47 % |
| Round Robin (`q=2`) | P1 0–2 · P2 2–4 · P3 4–6 · P1 6–8 · P2 8–9 · P3 9–11 · P1 11–12 · P3 12–15 · ociosa 15–17 · P4 17–19 | 9.00 | 4.75 | 1.00 | 89.47 % |
| Prioridades (sin desalojo) | P2 0–3 · P1 3–8 · P3 8–15 · ociosa 15–17 · P4 17–19 | 6.50 | 2.25 | 2.25 | 89.47 % |
| Prioridades (con desalojo) | P2 0–3 · P1 3–8 · P3 8–15 · ociosa 15–17 · P4 17–19 | 6.50 | 2.25 | 2.25 | 89.47 % |

- **Mejor algoritmo (menor espera promedio):** `SJF` (empatado con Prioridades con y sin desalojo).

## Criterios de desempate y notas

- **FCFS:** orden de llegada; ante empates, orden de registro en el archivo.
- **SJF:** menor ráfaga, luego menor llegada y finalmente orden de registro.
- **Round Robin:** los procesos que llegan durante un *quantum* se encolan antes de reencolar al proceso desalojado al expirar el *quantum*.
- **Prioridades:** menor número de prioridad (mayor precedencia), luego menor llegada y finalmente orden de registro; con desalojo habilitado solo se desaloja ante una prioridad estrictamente mayor (número estrictamente menor).
- En algoritmos no apropiativos (FCFS, SJF y Prioridades sin desalojo) el tiempo de respuesta coincide con el tiempo de espera; en Round Robin y Prioridades con desalojo pueden diferir (`RT ≤ WT`).
