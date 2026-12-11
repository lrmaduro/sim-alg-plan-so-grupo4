from tests.conftest import CASOS
from utils.archivos import cargar_procesos, guardar_procesos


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
