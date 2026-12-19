"""Motor de planificación: ejecuta algoritmos sobre copias limpias de procesos.

Contenido:
    - Tramo: intervalo del diagrama de Gantt.
    - EventoEstado: cambio de estado de un proceso en un instante.
    - ResultadoSimulacion: salida de una corrida.
    - Simulacion: núcleo simulado que usan los algoritmos. Lleva el reloj,
      la CPU, los procesos que aún no llegan, el Gantt y los eventos, y
      garantiza que solo haya UN proceso en la CPU y que cada cambio de
      estado respete el diagrama de estados.
    - simular(): punto de entrada que trabaja sobre copias de los procesos.

Simulación por eventos: el reloj no avanza de 1 en 1, salta al siguiente
instante relevante (fin de una ráfaga o llegada de un proceso). El
resultado es idéntico a avanzar unidad por unidad.

Reglas comunes a todos los algoritmos:
    1. El reloj empieza en t = 0. Sin procesos listos, la CPU queda ociosa
       hasta la siguiente llegada (tramo con id=None en el Gantt).
    2. Un proceso que llega justo cuando la CPU se libera ya compite por
       ella (llegada <= reloj).
    3. Procesos que llegan en el mismo instante entran a la cola de listos
       en el orden en que fueron registrados.
    4. Al terminar se verifican invariantes (todos terminados, Gantt
       continuo y sin solapes, cada proceso usó exactamente su ráfaga, la
       CPU nunca estuvo ociosa con procesos esperando). Si alguno falla se
       lanza ErrorSimulacion en lugar de devolver datos erróneos.
"""

from __future__ import annotations

import itertools
from collections import deque
from copy import deepcopy
from dataclasses import dataclass, field

from core.proceso import (Estado, Proceso, como_lista_de_procesos,
                          validar_conjunto_procesos)


class ErrorSimulacion(RuntimeError):
    """Error interno: un algoritmo usó mal el motor o rompió un invariante."""


@dataclass
class Tramo:
    """Intervalo del diagrama de Gantt: el proceso `id` usó la CPU en [inicio, fin).

    `id` es None cuando la CPU permaneció ociosa en ese intervalo.
    """

    id: str | None
    inicio: int
    fin: int

    @property
    def duracion(self) -> int:
        return self.fin - self.inicio

    @property
    def ocioso(self) -> bool:
        return self.id is None


@dataclass(frozen=True)
class EventoEstado:
    """Cambio de estado del proceso `id` en el instante `tiempo`."""

    tiempo: int
    id: str
    anterior: Estado
    nuevo: Estado

    def __str__(self) -> str:
        return (f"t={self.tiempo}: {self.id} "
                f"{self.anterior.value} -> {self.nuevo.value}")


@dataclass
class ResultadoSimulacion:
    """Salida de una corrida: procesos terminados y su diagrama de Gantt.

    `procesos` conserva el orden de registro; `eventos` lista los cambios de
    estado en orden cronológico (útil para mostrar la simulación paso a paso).
    """

    algoritmo: str
    procesos: list[Proceso]
    gantt: list[Tramo] = field(default_factory=list)
    eventos: list[EventoEstado] = field(default_factory=list)

    @property
    def orden_ejecucion(self) -> list[str]:
        """IDs en el orden en que ocuparon la CPU (sin tramos ociosos)."""
        return [t.id for t in self.gantt if t.id is not None]


# Orden de eventos simultáneos: primero lo que libera la CPU (terminar),
# luego lo que entra a la cola de listos y por último el despacho.
_RANGO_EVENTO = {Estado.TERMINADO: 0, Estado.LISTO: 1, Estado.EJECUTANDO: 2}


class Simulacion:
    """Núcleo simulado sobre el que trabajan los algoritmos.

    Un algoritmo usa únicamente estas operaciones:
        admitir_llegadas()  -> procesos que pasan de NUEVO a LISTO.
        esperar_hasta(t)    -> CPU ociosa hasta el instante t.
        despachar(p)        -> LISTO -> EJECUTANDO.
        ejecutar(p, n)      -> p usa la CPU n unidades (o hasta terminar);
                               si completa su ráfaga pasa a TERMINADO.
        desalojar(p)        -> EJECUTANDO -> LISTO (algoritmos apropiativos).
        resultado(nombre)   -> verifica invariantes y arma el resultado.

    Trabaja sobre los objetos recibidos (simular() ya entrega copias): valida
    el conjunto y reinicia cada PCB antes de empezar.
    """

    def __init__(self, procesos: list[Proceso]) -> None:
        self._reloj = 0
        self.procesos = validar_conjunto_procesos(procesos)
        for posicion, proceso in enumerate(self.procesos):
            proceso.reiniciar()
            proceso.orden = posicion
        self._por_llegar: deque[Proceso] = deque(
            sorted(self.procesos, key=lambda p: (p.llegada, p.orden))
        )
        self._en_cpu: Proceso | None = None
        self.gantt: list[Tramo] = []
        self._eventos: list[tuple[int, int, int, EventoEstado]] = []
        self._secuencia = itertools.count()

    # -- Consultas ----------------------------------------------------------

    @property
    def reloj(self) -> int:
        return self._reloj

    @property
    def en_cpu(self) -> Proceso | None:
        return self._en_cpu

    @property
    def hay_llegadas_pendientes(self) -> bool:
        return bool(self._por_llegar)

    @property
    def proxima_llegada(self) -> int | None:
        return self._por_llegar[0].llegada if self._por_llegar else None

    # -- Operaciones del núcleo --------------------------------------------

    def admitir_llegadas(self) -> list[Proceso]:
        """Pasa a LISTO todos los procesos con llegada <= reloj y los
        devuelve en orden de llegada (y de registro ante empates). El evento
        se registra en el instante real de llegada."""
        admitidos: list[Proceso] = []
        while self._por_llegar and self._por_llegar[0].llegada <= self._reloj:
            proceso = self._por_llegar.popleft()
            self._cambiar_estado(proceso, Estado.LISTO, proceso.llegada)
            admitidos.append(proceso)
        return admitidos

    def esperar_hasta(self, instante: int | None) -> None:
        """Deja la CPU ociosa desde el reloj actual hasta ``instante``."""
        if self._en_cpu is not None:
            raise ErrorSimulacion(
                f"No se puede dejar la CPU ociosa: '{self._en_cpu.id}' la "
                "está usando."
            )
        if instante is None or instante <= self._reloj:
            raise ErrorSimulacion(
                f"Espera inválida hasta t={instante} con el reloj en "
                f"t={self._reloj}."
            )
        self._agregar_tramo(None, self._reloj, instante)
        self._reloj = instante

    def despachar(self, proceso: Proceso) -> None:
        """Asigna la CPU a ``proceso`` (LISTO -> EJECUTANDO)."""
        if self._en_cpu is not None:
            raise ErrorSimulacion(
                f"No se puede despachar '{proceso.id}': la CPU está ocupada "
                f"por '{self._en_cpu.id}'."
            )
        if proceso.llegada > self._reloj:
            raise ErrorSimulacion(
                f"'{proceso.id}' no puede ejecutarse en t={self._reloj}: "
                f"llega en t={proceso.llegada}."
            )
        self._cambiar_estado(proceso, Estado.EJECUTANDO, self._reloj)
        if proceso.inicio is None:
            proceso.inicio = self._reloj  # Primera vez en la CPU.
        self._en_cpu = proceso

    def ejecutar(self, proceso: Proceso, unidades: int | None = None) -> int:
        """Ejecuta ``proceso`` y avanza el reloj.

        Sin ``unidades`` ejecuta hasta completar la ráfaga (no apropiativo);
        con ``unidades`` ejecuta como máximo esa cantidad (p. ej. un
        quantum). Si la ráfaga se completa, pasa a TERMINADO y libera la
        CPU. Devuelve las unidades ejecutadas.
        """
        if self._en_cpu is not proceso:
            raise ErrorSimulacion(
                f"'{proceso.id}' no puede ejecutarse: no fue despachado."
            )
        if unidades is None:
            unidades = proceso.restante
        elif isinstance(unidades, bool) or not isinstance(unidades, int) \
                or unidades < 1:
            raise ErrorSimulacion(
                f"Unidades de ejecución inválidas: {unidades!r}."
            )
        unidades = min(unidades, proceso.restante)

        self._agregar_tramo(proceso.id, self._reloj, self._reloj + unidades)
        self._reloj += unidades
        proceso.restante -= unidades

        if proceso.restante == 0:
            self._cambiar_estado(proceso, Estado.TERMINADO, self._reloj)
            proceso.fin = self._reloj
            self._en_cpu = None
        return unidades

    def desalojar(self, proceso: Proceso) -> None:
        """Quita la CPU a ``proceso`` sin terminarlo (EJECUTANDO -> LISTO)."""
        if self._en_cpu is not proceso:
            raise ErrorSimulacion(
                f"No se puede desalojar '{proceso.id}': no está en la CPU."
            )
        self._cambiar_estado(proceso, Estado.LISTO, self._reloj)
        self._en_cpu = None

    def resultado(self, algoritmo: str) -> ResultadoSimulacion:
        """Verifica los invariantes y devuelve el ResultadoSimulacion."""
        self.verificar_invariantes()
        return ResultadoSimulacion(
            algoritmo=algoritmo,
            procesos=list(self.procesos),
            gantt=list(self.gantt),
            eventos=[e for *_, e in sorted(self._eventos,
                                           key=lambda x: x[:3])],
        )

    # -- Soporte interno ----------------------------------------------------

    def _cambiar_estado(self, proceso: Proceso, nuevo: Estado,
                        tiempo: int) -> None:
        anterior = proceso.cambiar_estado(nuevo)
        evento = EventoEstado(tiempo, proceso.id, anterior, nuevo)
        self._eventos.append(
            (tiempo, _RANGO_EVENTO[nuevo], next(self._secuencia), evento)
        )

    def _agregar_tramo(self, id_proceso: str | None, inicio: int,
                       fin: int) -> None:
        # Une tramos contiguos del mismo dueño (p. ej. un proceso que sigue
        # en la CPU tras agotar su quantum porque no había otro listo).
        if self.gantt and self.gantt[-1].id == id_proceso \
                and self.gantt[-1].fin == inicio:
            inicio = self.gantt.pop().inicio
        self.gantt.append(Tramo(id_proceso, inicio, fin))

    # -- Verificación final -------------------------------------------------

    def verificar_invariantes(self) -> None:
        """Comprueba que la simulación sea coherente con la teoría; lanza
        ErrorSimulacion si detecta cualquier anomalía."""
        def fallo(mensaje: str) -> None:
            raise ErrorSimulacion(f"Invariante violado: {mensaje}")

        if self._en_cpu is not None or self._por_llegar:
            fallo("la simulación terminó con procesos sin atender.")
        for p in self.procesos:
            if not p.terminado or p.restante != 0:
                fallo(f"'{p.id}' no terminó.")
            if p.inicio is None or p.inicio < p.llegada:
                fallo(f"'{p.id}' se ejecutó antes de llegar.")
            if p.fin is None or p.fin < p.inicio + p.rafaga:
                fallo(f"'{p.id}' tiene un tiempo de fin imposible.")

        if not self.gantt or self.gantt[0].inicio != 0:
            fallo("el diagrama de Gantt no comienza en t = 0.")
        for previo, actual in zip(self.gantt, self.gantt[1:]):
            if previo.fin != actual.inicio:
                fallo(f"hueco o solape en t={previo.fin}.")
        if any(t.duracion <= 0 for t in self.gantt):
            fallo("hay tramos de duración nula o negativa.")
        if self.gantt[-1].fin != self._reloj:
            fallo("el Gantt no termina en el reloj final.")

        uso: dict[str, int] = {}
        primero: dict[str, int] = {}
        ultimo: dict[str, int] = {}
        for t in self.gantt:
            if t.id is not None:
                uso[t.id] = uso.get(t.id, 0) + t.duracion
                primero.setdefault(t.id, t.inicio)
                ultimo[t.id] = t.fin
        for p in self.procesos:
            if uso.get(p.id, 0) != p.rafaga:
                fallo(f"'{p.id}' usó {uso.get(p.id, 0)} unidades de CPU y "
                      f"su ráfaga es {p.rafaga}.")
            if primero[p.id] != p.inicio or ultimo[p.id] != p.fin:
                fallo(f"los tiempos de '{p.id}' no coinciden con el Gantt.")

        # CPU ociosa con trabajo pendiente: para cada hueco [a, b) basta mirar
        # la mayor finalización entre los procesos que llegaron antes de b.
        por_llegada = sorted(self.procesos, key=lambda p: p.llegada)
        indice, max_fin = 0, -1
        for t in self.gantt:
            if not t.ocioso:
                continue
            while indice < len(por_llegada) \
                    and por_llegada[indice].llegada < t.fin:
                max_fin = max(max_fin, por_llegada[indice].fin)
                indice += 1
            if max_fin > t.inicio:
                fallo(f"CPU ociosa en [{t.inicio}, {t.fin}) con procesos "
                      "esperando en la cola de listos.")


def simular(algoritmo, procesos: list[Proceso]) -> ResultadoSimulacion:
    """Ejecuta `algoritmo` sobre una copia profunda de `procesos`.

    No modifica la lista ni los objetos `Proceso` originales, así que el
    mismo conjunto puede simularse con varios algoritmos seguidos. Lanza
    ErrorValidacion (subclase de ValueError) si los datos son inválidos.
    """
    copia = deepcopy(como_lista_de_procesos(procesos))
    return algoritmo.planificar(copia)
