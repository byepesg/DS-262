import random

import pytest

from aegis_ds.heap import MinHeap


def test_extrae_en_orden_ascendente():
    h = MinHeap()
    valores = [5, 3, 8, 1, 9, 2]
    for v in valores:
        h.insertar(v, f"valor-{v}")
    extraidos = [h.extraer_minimo()[0] for _ in valores]
    assert extraidos == sorted(valores)


def test_heap_vacio_lanza_error():
    h = MinHeap()
    with pytest.raises(IndexError):
        h.extraer_minimo()


def test_prioridades_repetidas():
    h = MinHeap()
    h.insertar(1, "a")
    h.insertar(1, "b")
    h.insertar(1, "c")
    extraidos = {h.extraer_minimo()[1] for _ in range(3)}
    assert extraidos == {"a", "b", "c"}


def test_contra_sorted_con_entrada_aleatoria():
    random.seed(42)
    valores = [random.randint(-1000, 1000) for _ in range(500)]
    h = MinHeap()
    for v in valores:
        h.insertar(v, v)
    extraidos = [h.extraer_minimo()[0] for _ in valores]
    assert extraidos == sorted(valores)
