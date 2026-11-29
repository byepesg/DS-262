"""Heap binario, cola de prioridad y seleccion de los k mejores.

Uso en AEGIS: priorizar alertas por urgencia (nivel de regla, CVSS, KEV, EPSS) y, al fusionar los resultados del grafo y de los vectores, quedarse con los k mejores
SIN ordenar todo. Complejidad: push / pop O(log n); peek O(1); construir desde n elementos O(n) (heapify de Floyd); top-k O(n log k) frente a O(n log n) de ordenar.

El heap es un arreglo donde el hijo de i esta en 2i+1 y 2i+2. El criterio de orden se inyecta con `before(a, b)`: True si `a` debe salir ANTES que `b`.
"""
from __future__ import annotations

from typing import Any, Callable, Generic, Iterable, Iterator, TypeVar

T = TypeVar("T")


class BinaryHeap(Generic[T]):
    __slots__ = ("_a", "_before")

    def __init__(self, items: Iterable[T] = (), *, before: Callable[[T, T], bool] | None = None) -> None:
        self._before: Callable[[T, T], bool] = before or (lambda a, b: a < b)    # por defecto: heap de minimos
        self._a: list[T] = list(items)
        for i in range(len(self._a) // 2 - 1, -1, -1):                             # heapify de Floyd: O(n)
            self._sift_down(i)

    def _sift_up(self, i: int) -> None:
        a, before = self._a, self._before
        item = a[i]
        while i > 0:
            parent = (i - 1) >> 1
            if before(item, a[parent]):
                a[i] = a[parent]
                i = parent
            else:
                break
        a[i] = item

    def _sift_down(self, i: int) -> None:
        a, before, n = self._a, self._before, len(self._a)
        item = a[i]
        while True:
            left = 2 * i + 1
            if left >= n:
                break
            best = left
            right = left + 1
            if right < n and before(a[right], a[left]):
                best = right
            if before(a[best], item):
                a[i] = a[best]
                i = best
            else:
                break
        a[i] = item

    def push(self, item: T) -> None:
        self._a.append(item)
        self._sift_up(len(self._a) - 1)

    def pop(self) -> T:
        if not self._a:
            raise IndexError("pop de un heap vacio")
        top = self._a[0]
        last = self._a.pop()
        if self._a:
            self._a[0] = last
            self._sift_down(0)
        return top

    def peek(self) -> T:
        if not self._a:
            raise IndexError("peek de un heap vacio")
        return self._a[0]

    def replace_top(self, item: T) -> T:
        """Saca la raiz y mete `item` en UNA sola pasada hacia abajo (mas barato que pop + push)."""
        if not self._a:
            raise IndexError("replace_top de un heap vacio")
        top = self._a[0]
        self._a[0] = item
        self._sift_down(0)
        return top

    def __len__(self) -> int:
        return len(self._a)

    def __bool__(self) -> bool:
        return bool(self._a)

    def __iter__(self) -> Iterator[T]:
        """Recorre en el orden interno del arreglo (NO ordenado)."""
        return iter(self._a)

    def is_valid(self) -> bool:
        """Comprueba el invariante del heap (para pruebas): ningun hijo debe salir antes que su padre."""
        a = self._a
        return all(not self._before(a[i], a[(i - 1) >> 1]) for i in range(1, len(a)))


class PriorityQueue(Generic[T]):
    """Cola de prioridad ESTABLE: ante prioridades iguales sale primero el que entro primero (orden determinista).

    `max_first=False` (por defecto): sale primero la prioridad MENOR. `max_first=True`: sale primero la MAYOR (p. ej. urgencia).
    """

    __slots__ = ("_h", "_seq", "_max")

    def __init__(self, items: Iterable[tuple[T, Any]] = (), *, max_first: bool = False) -> None:
        self._max = max_first
        self._seq = 0
        entries = []
        for item, prio in items:
            entries.append(self._entry(item, prio))
        self._h: BinaryHeap[tuple[Any, int, T]] = BinaryHeap(entries, before=self._cmp)

    def _entry(self, item: T, prio: Any) -> tuple[Any, int, T]:
        if prio != prio:                                  # NaN: romperia el orden total
            raise ValueError("la prioridad no puede ser NaN")
        self._seq += 1
        return (prio, self._seq, item)

    def _cmp(self, x: tuple[Any, int, T], y: tuple[Any, int, T]) -> bool:
        if x[0] == y[0]:
            return x[1] < y[1]
        return x[0] > y[0] if self._max else x[0] < y[0]

    def push(self, item: T, priority: Any) -> None:
        self._h.push(self._entry(item, priority))

    def pop(self) -> T:
        return self._h.pop()[2]

    def pop_with_priority(self) -> tuple[T, Any]:
        prio, _, item = self._h.pop()
        return item, prio

    def peek(self) -> T:
        return self._h.peek()[2]

    def __len__(self) -> int:
        return len(self._h)

    def __bool__(self) -> bool:
        return bool(self._h)


def top_k(iterable: Iterable[T], k: int, *, key: Callable[[T], Any] | None = None, largest: bool = True) -> list[T]:
    """Los `k` mejores elementos en O(n log k) y O(k) de memoria, recorriendo `iterable` UNA vez.

    Mantiene un heap acotado cuya raiz es el PEOR de los k actuales; un elemento nuevo solo entra si supera a esa raiz.
    Devuelve del mejor al peor; ante empates gana el que aparecio primero (estable). `largest=False` devuelve los k menores.
    """
    if k < 0:
        raise ValueError("k no puede ser negativo")
    if k == 0:
        return []
    kf = key or (lambda x: x)

    def worse(x: tuple[Any, int, T], y: tuple[Any, int, T]) -> bool:      # x esta MAS arriba (es peor) que y
        if x[0] == y[0]:
            return x[1] > y[1]                                            # a igual puntaje, el que llego despues es peor
        return x[0] < y[0] if largest else x[0] > y[0]

    heap: BinaryHeap[tuple[Any, int, T]] = BinaryHeap(before=worse)
    for seq, item in enumerate(iterable):
        score = kf(item)
        if score != score:
            raise ValueError("el puntaje no puede ser NaN")
        entry = (score, seq, item)
        if len(heap) < k:
            heap.push(entry)
        elif worse(heap.peek(), entry):                                   # la raiz es peor que el nuevo: se reemplaza
            heap.replace_top(entry)
    out = []
    while heap:
        out.append(heap.pop())                                            # sale del peor al mejor
    out.reverse()
    return [e[2] for e in out]
