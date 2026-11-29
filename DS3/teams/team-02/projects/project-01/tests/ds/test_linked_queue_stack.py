import random

import pytest

from aegis.ds import DoublyLinkedList, Queue, Stack


# ---------------- lista doblemente enlazada ----------------
def test_lista_orden_y_extremos():
    l = DoublyLinkedList()
    a, b, c = l.push_back(1), l.push_back(2), l.push_front(0)
    assert list(l) == [0, 1, 2] and len(l) == 3 and l.peek_front() == 0 and l.peek_back() == 2
    assert l.remove(b) == 2 and list(l) == [0, 1]
    l.move_to_front(a)
    assert list(l) == [1, 0]
    assert l.pop_back() == 0 and l.pop_back() == 1 and len(l) == 0


def test_lista_vacia_y_nodo_ajeno():
    l = DoublyLinkedList()
    for f in (l.pop_back, l.peek_front, l.peek_back):
        with pytest.raises(IndexError):
            f()
    n = l.push_back("x")
    l.remove(n)
    with pytest.raises(ValueError):
        l.remove(n)                      # ya no esta enlazado
    with pytest.raises(ValueError):
        l.move_to_front(n)


def test_lista_clear_desenlaza():
    l = DoublyLinkedList()
    nodos = [l.push_back(i) for i in range(5)]
    l.clear()
    assert len(l) == 0 and list(l) == []
    assert all(n.prev is None and n.next is None for n in nodos)
    l.push_back(9)
    assert list(l) == [9]


def test_lista_contra_referencia_aleatoria():
    rng = random.Random(1)
    l, ref, nodos = DoublyLinkedList(), [], []
    for _ in range(3000):
        op = rng.random()
        if op < 0.35:
            v = rng.randrange(1000); nodos.append(l.push_front(v)); ref.insert(0, v)
        elif op < 0.6:
            v = rng.randrange(1000); nodos.append(l.push_back(v)); ref.append(v)
        elif op < 0.8 and nodos:
            i = rng.randrange(len(nodos)); n = nodos[i]
            idx = [x for x in list(l)]  # orden actual
            pos = _posicion(l, n)
            assert l.remove(n) == ref.pop(pos); nodos.pop(i)
        elif nodos:
            n = rng.choice(nodos); pos = _posicion(l, n); l.move_to_front(n); ref.insert(0, ref.pop(pos))
        assert list(l) == ref and len(l) == len(ref)


def _posicion(l, nodo):
    cur, i = l._head.next, 0
    while cur is not nodo:
        cur, i = cur.next, i + 1
    return i


# ---------------- cola ----------------
def test_cola_fifo():
    q = Queue()
    assert not q and len(q) == 0
    for i in range(5):
        q.enqueue(i)
    assert len(q) == 5 and q.peek() == 0 and list(q) == [0, 1, 2, 3, 4] and bool(q)
    assert [q.dequeue() for _ in range(5)] == [0, 1, 2, 3, 4] and len(q) == 0


def test_cola_vacia_y_reuso():
    q = Queue([1])
    q.dequeue()
    for f in (q.dequeue, q.peek):
        with pytest.raises(IndexError):
            f()
    q.enqueue(7)                          # la cola vuelve a funcionar tras vaciarse (cola y cabeza reiniciadas)
    assert q.dequeue() == 7
    q.enqueue(1); q.enqueue(2); q.clear()
    assert len(q) == 0 and list(q) == []


def test_cola_contra_lista_aleatoria():
    rng = random.Random(2)
    q, ref = Queue(), []
    for _ in range(4000):
        if ref and rng.random() < 0.45:
            assert q.dequeue() == ref.pop(0)
        else:
            v = rng.randrange(100); q.enqueue(v); ref.append(v)
        assert len(q) == len(ref) and list(q) == ref


# ---------------- pila ----------------
def test_pila_lifo():
    s = Stack([1, 2])
    s.push(3)
    assert len(s) == 3 and s.peek() == 3 and list(s) == [3, 2, 1] and bool(s)
    assert [s.pop(), s.pop(), s.pop()] == [3, 2, 1]
    assert not s
    for f in (s.pop, s.peek):
        with pytest.raises(IndexError):
            f()
    s.push(1); s.clear()
    assert len(s) == 0
