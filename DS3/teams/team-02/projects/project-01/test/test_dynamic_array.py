import pytest

from aegis_ds.dynamic_array import DynamicArray


def test_agregar_y_obtener():
    a = DynamicArray(capacidad_inicial=2)
    a.agregar(10)
    a.agregar(20)
    a.agregar(30)  # fuerza una redimension
    assert len(a) == 3
    assert a.obtener(0) == 10
    assert a.obtener(1) == 20
    assert a.obtener(2) == 30


def test_establecer():
    a = DynamicArray()
    a.agregar(1)
    a.establecer(0, 99)
    assert a.obtener(0) == 99


def test_quitar_ultimo():
    a = DynamicArray(capacidad_inicial=1)
    for i in range(10):
        a.agregar(i)
    for i in reversed(range(10)):
        assert a.quitar_ultimo() == i
    assert len(a) == 0


def test_errores_de_rango():
    a = DynamicArray()
    with pytest.raises(IndexError):
        a.obtener(0)
    with pytest.raises(IndexError):
        a.quitar_ultimo()


def test_crecimiento_mantiene_orden_con_muchos_elementos():
    a = DynamicArray(capacidad_inicial=1)
    n = 1000
    for i in range(n):
        a.agregar(i)
    assert len(a) == n
    for i in range(n):
        assert a.obtener(i) == i


def test_iteracion():
    a = DynamicArray()
    for i in range(5):
        a.agregar(i)
    assert list(a) == [0, 1, 2, 3, 4]
