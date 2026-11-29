import pytest

from aegis_ds.queue import LinkedQueue
from aegis_ds.stack import Stack


def test_stack_lifo():
    s = Stack()
    s.apilar(1)
    s.apilar(2)
    s.apilar(3)
    assert s.tope() == 3
    assert s.desapilar() == 3
    assert s.desapilar() == 2
    assert s.desapilar() == 1
    assert s.esta_vacia()


def test_stack_vacia_lanza_error():
    s = Stack()
    with pytest.raises(IndexError):
        s.desapilar()
    with pytest.raises(IndexError):
        s.tope()


def test_queue_fifo():
    q = LinkedQueue()
    q.encolar("a")
    q.encolar("b")
    q.encolar("c")
    assert q.desencolar() == "a"
    assert q.desencolar() == "b"
    assert q.desencolar() == "c"
    assert q.esta_vacia()


def test_queue_vacia_lanza_error():
    q = LinkedQueue()
    with pytest.raises(IndexError):
        q.desencolar()


def test_queue_intercalando_encolar_desencolar():
    q = LinkedQueue()
    q.encolar(1)
    q.encolar(2)
    assert q.desencolar() == 1
    q.encolar(3)
    assert q.desencolar() == 2
    assert q.desencolar() == 3
    assert len(q) == 0
