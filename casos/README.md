# Casos de Prueba

| Archivo | Contenido |
|---|---|
| `conjunto1.csv` | Conjunto 1 obligatorio: procesos básicos (enunciado sección 5.1). |
| `conjunto2.csv` | Conjunto 2 obligatorio: procesos variados (enunciado sección 5.1). |
| `conjunto3.csv` | Conjunto 3 propio (**borrador**): llegadas simultáneas en `t=0` y hueco de CPU ociosa (`t=15..17`) para probar casos borde. |

**Convención de prioridad:** número menor = mayor prioridad (`1 > 2 > 3`).

## Resultados esperados (verificados a mano)

Verificados también por `tests/test_fcfs.py` y `tests/test_sjf.py`. El reloj empieza en `t=0`; "ociosa" es CPU sin trabajo. Round Robin y Prioridades quedan pendientes de documentar al implementarse.

| Conjunto | Algoritmo | Diagrama de Gantt | Retorno prom. | Espera prom. | Respuesta prom. | Utilización CPU |
|---|---|---|---|---|---|---|
| 1 | FCFS | P1 0–8 · P2 8–12 · P3 12–21 · P4 21–26 | 15.25 | 8.75 | 8.75 | 100 % |
| 1 | SJF | P1 0–8 · P2 8–12 · P4 12–17 · P3 17–26 | 14.25 | 7.75 | 7.75 | 100 % |
| 2 | FCFS | P1 0–10 · P2 10–13 · P3 13–19 · P4 19–20 · P5 20–24 | 13.20 | 8.40 | 8.40 | 100 % |
| 2 | SJF | P1 0–10 · P4 10–11 · P2 11–14 · P5 14–18 · P3 18–24 | 11.40 | 6.60 | 6.60 | 100 % |
| 3 | FCFS | P1 0–5 · P2 5–8 · P3 8–15 · ociosa 15–17 · P4 17–19 | 7.00 | 2.75 | 2.75 | 89.47 % |
| 3 | SJF | P2 0–3 · P1 3–8 · P3 8–15 · ociosa 15–17 · P4 17–19 | 6.50 | 2.25 | 2.25 | 89.47 % |

Criterios de desempate: FCFS → orden de registro ante llegadas iguales. SJF → menor ráfaga, luego menor llegada, luego orden de registro. En FCFS y SJF (no apropiativos) la respuesta coincide con la espera.
