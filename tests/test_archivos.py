"""Pruebas de carga, guardado, generación y exportación de reportes CSV/JSON."""

import csv
import json

import pytest

from core.algoritmos import FCFS, SJF
from core.metricas import calcular_metricas
from core.scheduler import simular
from tests.conftest import CASOS
from utils.archivos import (
    CAMPOS_REPORTE_CSV,
    cargar_procesos,
    exportar_reporte_csv,
    exportar_reporte_json,
    guardar_procesos,
)
from utils.generador import generar_procesos


def test_carga_conjunto1():
    procesos = cargar_procesos(CASOS / "conjunto1.csv")
    assert [p.id for p in procesos] == ["P1", "P2", "P3", "P4"]
    assert [p.rafaga for p in procesos] == [8, 4, 9, 5]


def test_carga_conjunto2():
    assert len(cargar_procesos(CASOS / "conjunto2.csv")) == 5


def test_guardar_y_recargar_procesos_csv(tmp_path):
    originales = cargar_procesos(CASOS / "conjunto1.csv")
    destino = tmp_path / "copia.csv"
    guardar_procesos(originales, destino)
    recargados = cargar_procesos(destino)
    assert [(p.id, p.llegada, p.rafaga, p.prioridad) for p in recargados] == [
        (p.id, p.llegada, p.rafaga, p.prioridad) for p in originales
    ]


def test_cargar_procesos_json_y_prioridad_por_defecto(tmp_path):
    archivo = tmp_path / "procesos.json"
    archivo.write_text(
        json.dumps(
            [
                {"id": "P1", "llegada": 0, "rafaga": 4, "prioridad": 1},
                {"id": "P2", "llegada": 2, "rafaga": 3},
            ]
        ),
        encoding="utf-8",
    )
    procesos = cargar_procesos(archivo)
    assert [(p.id, p.llegada, p.rafaga, p.prioridad) for p in procesos] == [
        ("P1", 0, 4, 1),
        ("P2", 2, 3, 0),
    ]


def test_cargar_procesos_rechaza_errores(tmp_path):
    # Extensión no soportada
    txt = tmp_path / "datos.txt"
    txt.write_text("hola", encoding="utf-8")
    with pytest.raises(ValueError):
        cargar_procesos(txt)

    # JSON mal formado
    mal_json = tmp_path / "mal.json"
    mal_json.write_text("{invalido", encoding="utf-8")
    with pytest.raises(ValueError):
        cargar_procesos(mal_json)

    # JSON con objeto en lugar de lista
    no_lista = tmp_path / "objeto.json"
    no_lista.write_text('{"id": "P1"}', encoding="utf-8")
    with pytest.raises(ValueError):
        cargar_procesos(no_lista)

    # CSV sin filas de datos
    vacio = tmp_path / "vacio.csv"
    vacio.write_text("id,llegada,rafaga,prioridad\n", encoding="utf-8")
    with pytest.raises(ValueError):
        cargar_procesos(vacio)

    # IDs duplicados sin distinguir mayúsculas
    duplicados = tmp_path / "dup.csv"
    duplicados.write_text(
        "id,llegada,rafaga,prioridad\nP1,0,4,1\np1,1,3,2\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        cargar_procesos(duplicados)

    # Booleano en JSON rechazado
    booleano = tmp_path / "bool.json"
    booleano.write_text(
        json.dumps([{"id": "P1", "llegada": True, "rafaga": 4, "prioridad": 1}]),
        encoding="utf-8",
    )
    with pytest.raises(ValueError):
        cargar_procesos(booleano)


def test_exportar_reporte_csv_completo_y_sin_nulos(conjunto1, tmp_path):
    m_fcfs = calcular_metricas(simular(FCFS(), conjunto1))
    m_sjf = calcular_metricas(simular(SJF(), conjunto1))

    destino = tmp_path / "salidas" / "reporte.csv"
    exportar_reporte_csv([m_fcfs, m_sjf], destino)

    assert destino.exists()
    with destino.open(newline="", encoding="utf-8") as archivo:
        lector = csv.DictReader(archivo)
        assert lector.fieldnames == CAMPOS_REPORTE_CSV
        filas = list(lector)

    # 4 procesos + 1 fila resumen por cada algoritmo = 10 filas
    assert len(filas) == 10

    # Ninguna celda debe quedar vacía ni nula
    for fila in filas:
        for campo, valor in fila.items():
            assert valor is not None and valor != "", f"Celda vacía en {campo}"

    resumenes = {f["algoritmo"]: f for f in filas if f["tipo"] == "resumen"}
    assert set(resumenes) == {"FCFS", "SJF"}
    assert resumenes["SJF"]["es_mejor"] == "Si"
    assert resumenes["FCFS"]["es_mejor"] == "No"
    assert float(resumenes["SJF"]["espera_promedio"]) == pytest.approx(7.75)
    assert float(resumenes["FCFS"]["retorno_promedio"]) == pytest.approx(15.25)
    assert float(resumenes["SJF"]["utilizacion_cpu"]) == pytest.approx(100.0)


def test_exportar_reporte_json_completo_y_sin_nulos(conjunto3, tmp_path):
    m_fcfs = calcular_metricas(simular(FCFS(), conjunto3))
    m_sjf = calcular_metricas(simular(SJF(), conjunto3))

    destino = tmp_path / "salidas" / "reporte.json"
    exportar_reporte_json([m_fcfs, m_sjf], destino)

    assert destino.exists()
    datos = json.loads(destino.read_text(encoding="utf-8"))

    # Verificar que no existan valores null en ningún nivel del JSON
    def _sin_nulos(obj) -> None:
        assert obj is not None
        if isinstance(obj, dict):
            for valor in obj.values():
                _sin_nulos(valor)
        elif isinstance(obj, list):
            for elem in obj:
                _sin_nulos(elem)

    _sin_nulos(datos)

    assert datos["total_algoritmos"] == 2
    assert datos["mejor_algoritmo"]["algoritmo"] == "SJF"
    assert datos["mejor_algoritmo"]["espera_promedio"] == pytest.approx(2.25)
    assert datos["mejor_algoritmo"]["utilizacion_cpu"] == pytest.approx(89.4737, rel=1e-4)

    assert [c["algoritmo"] for c in datos["comparativa"]] == ["SJF", "FCFS"]
    assert datos["comparativa"][0]["es_mejor"] is True
    assert datos["comparativa"][1]["es_mejor"] is False

    assert len(datos["resultados"]) == 2
    assert len(datos["resultados"][0]["por_proceso"]) == 4


def test_exportar_reportes_rechaza_lista_vacia(tmp_path):
    with pytest.raises(ValueError):
        exportar_reporte_csv([], tmp_path / "vacio.csv")
    with pytest.raises(ValueError):
        exportar_reporte_json([], tmp_path / "vacio.json")


def test_generar_procesos_reproducible_y_validado():
    lote_a = generar_procesos(5, max_llegada=8, max_rafaga=6, max_prioridad=3, semilla=42)
    lote_b = generar_procesos(5, max_llegada=8, max_rafaga=6, max_prioridad=3, semilla=42)
    assert [(p.id, p.llegada, p.rafaga, p.prioridad) for p in lote_a] == [
        (p.id, p.llegada, p.rafaga, p.prioridad) for p in lote_b
    ]
    assert len(lote_a) == 5

    with pytest.raises(ValueError):
        generar_procesos(0)
    with pytest.raises(ValueError):
        generar_procesos(3, max_llegada=-1)
    with pytest.raises(ValueError):
        generar_procesos(3, max_rafaga=0)
    with pytest.raises(ValueError):
        generar_procesos(3, max_prioridad=0)
