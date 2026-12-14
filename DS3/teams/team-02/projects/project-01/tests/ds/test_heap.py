import heapq
import random

import pytest

from aegis.ds import BinaryHeap, PriorityQueue, top_k


def test_heap_minimos_y_invariante():
    h = BinaryHeap([5, 3, 8, 1, 9, 2])
    assert h.is_valid() and h.peek() == 1 and len(h) == 6 and bool(h)
    assert [h.pop() for _ in range(6)] == [1, 2, 3, 5, 8, 9]
    for f in (h.pop, h.peek):
        with pytest.raises(IndexError):
            f()
    with pytest.raises(IndexError):
        h.replace_top(1)


def test_heap_maximos_con_before():
    h = BinaryHeap([5, 3, 8], before=lambda a, b: a > b)
    h.push(10)
    assert [h.pop() for _ in range(4)] == [10, 8, 5, 3]


def test_heap_contra_heapq_aleatorio():
    rng = random.Random(3)
    h, ref = BinaryHeap(), []
    for _ in range(5000):
        if ref and rng.random() < 0.4:
            assert h.pop() == heapq.heappop(ref)
        else:
            v = rng.randrange(-500, 500); h.push(v); heapq.heappush(ref, v)
        assert len(h) == len(ref)
    assert h.is_valid() and sorted(h) == sorted(ref)


def test_heap_heapify_y_replace_top():
    rng = random.Random(4)
    datos = [rng.randrange(1000) for _ in range(500)]
    h = BinaryHeap(datos)
    assert h.is_valid()
    minimo = h.replace_top(2000)
    assert minimo == min(datos) and h.is_valid() and len(h) == 500


def test_cola_prioridad_estable_y_orden():
    pq = PriorityQueue([("a", 2), ("b", 1), ("c", 2), ("d", 1)])
    assert [pq.pop() for _ in range(4)] == ["b", "d", "a", "c"]          # menor primero; empates por orden de llegada
    mx = PriorityQueue(max_first=True)
    for item, p in (("x", 1), ("y", 9), ("z", 9), ("w", 5)):
        mx.push(item, p)
    assert mx.peek() == "y" and len(mx) == 4 and bool(mx)
    assert [mx.pop_with_priority() for _ in range(4)] == [("y", 9), ("z", 9), ("w", 5), ("x", 1)]


def test_cola_prioridad_nan_y_vacia():
    pq = PriorityQueue()
    with pytest.raises(ValueError):
        pq.push("x", float("nan"))
    with pytest.raises(ValueError):
        PriorityQueue([("x", float("nan"))])
    with pytest.raises(IndexError):
        pq.pop()


def test_cola_prioridad_tuplas_como_prioridad():
    pq = PriorityQueue(max_first=True)
    pq.push("bajo", (1, 0.2)); pq.push("alto", (3, 0.1)); pq.push("medio", (3, 0.05))
    assert [pq.pop() for _ in range(3)] == ["alto", "medio", "bajo"]


@pytest.mark.parametrize("largest", [True, False])
def test_top_k_contra_sorted(largest):
    rng = random.Random(5 + largest)
    for _ in range(200):
        datos = [(rng.randrange(20), i) for i in range(rng.randrange(0, 60))]       # muchos empates a proposito
        k = rng.randrange(0, 15)
        esperado = sorted(datos, key=lambda p: p[0], reverse=largest)[:k]            # sorted es estable: mismo desempate
        assert top_k(datos, k, key=lambda p: p[0], largest=largest) == esperado


def test_top_k_bordes():
    assert top_k([3, 1, 2], 0) == []
    assert top_k([], 3) == []
    assert top_k([3, 1, 2], 10) == [3, 2, 1]
    assert top_k(iter([4, 9, 1]), 2) == [9, 4]                                       # acepta iteradores (una sola pasada)
    with pytest.raises(ValueError):
        top_k([1], -1)
    with pytest.raises(ValueError):
        top_k([1.0, float("nan")], 1)
