import pytest

from core.proceso import Estado, Proceso


def test_proceso_nuevo_inicia_con_restante_igual_a_rafaga():
    p = Proceso("P1", llegada=0, rafaga=8, prioridad=3)
    assert p.estado is Estado.NUEVO
    assert p.restante == 8


@pytest.mark.parametrize("id_proc, llegada, rafaga", [("", 0, 5), ("  ", 0, 5), ("P1", -1, 5), ("P1", 0, 0), ("P1", 0, -3)])
def test_proceso_rechaza_valores_invalidos(id_proc, llegada, rafaga):
    with pytest.raises(ValueError):
        Proceso(id_proc, llegada=llegada, rafaga=rafaga)
