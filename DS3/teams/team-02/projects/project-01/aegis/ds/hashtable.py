"""Tabla hash con encadenamiento separado.

Uso en AEGIS: buscar entidades por ID al instante (T1566, CVE-2024-3400) y base del cache LRU.
Cada cubeta es una lista enlazada de entradas; con capacidad potencia de 2 el indice sale de una mascara de bits. Cuando el factor de carga supera 0.75 la capacidad se duplica y
se re-reparten las entradas, de modo que las cadenas siguen siendo cortas: buscar / insertar / borrar son O(1) en promedio (O(n) en el peor caso si todo colisiona);
el redimensionado cuesta O(n) pero ocurre pocas veces (O(1) amortizado).
"""
from __future__ import annotations

from typing import Any, Generic, Hashable, Iterator, TypeVar

K = TypeVar("K", bound=Hashable)
V = TypeVar("V")
_VACIO: Any = object()                               # centinela para distinguir "no esta" de "esta con valor None"


class _Entry(Generic[K, V]):
    __slots__ = ("key", "hash", "value", "next")

    def __init__(self, key: K, h: int, value: V, nxt: "_Entry[K, V] | None") -> None:
        self.key = key
        self.hash = h
        self.value = value
        self.next = nxt


class HashTable(Generic[K, V]):
    MAX_LOAD = 0.75

    def __init__(self, initial_capacity: int = 16) -> None:
        if initial_capacity < 1:
            raise ValueError("la capacidad inicial debe ser >= 1")
        cap = 1
        while cap < initial_capacity:
            cap <<= 1
        self._buckets: list[_Entry[K, V] | None] = [None] * cap
        self._n = 0

    @staticmethod
    def _spread(h: int) -> int:
        return h ^ (h >> 16)                          # mezcla los bits altos hacia los bajos para repartir mejor

    def _index(self, h: int) -> int:
        return h & (len(self._buckets) - 1)

    def _find(self, key: K, h: int) -> "_Entry[K, V] | None":
        e = self._buckets[self._index(h)]
        while e is not None:
            if e.hash == h and (e.key is key or e.key == key):
                return e
            e = e.next
        return None

    def _resize(self) -> None:
        old = self._buckets
        self._buckets = [None] * (len(old) * 2)
        for head in old:
            e = head
            while e is not None:
                nxt = e.next
                i = self._index(e.hash)
                e.next = self._buckets[i]
                self._buckets[i] = e
                e = nxt

    # -- API -------------------------------------------------------------
    def put(self, key: K, value: V) -> None:
        h = self._spread(hash(key))
        e = self._find(key, h)
        if e is not None:
            e.value = value
            return
        i = self._index(h)
        self._buckets[i] = _Entry(key, h, value, self._buckets[i])
        self._n += 1
        if self._n > self.MAX_LOAD * len(self._buckets):
            self._resize()

    def get(self, key: K, default: Any = None) -> Any:
        e = self._find(key, self._spread(hash(key)))
        return default if e is None else e.value

    def remove(self, key: K) -> V:
        """Borra y devuelve el valor; KeyError si no estaba."""
        h = self._spread(hash(key))
        i = self._index(h)
        prev: _Entry[K, V] | None = None
        e = self._buckets[i]
        while e is not None:
            if e.hash == h and (e.key is key or e.key == key):
                if prev is None:
                    self._buckets[i] = e.next
                else:
                    prev.next = e.next
                self._n -= 1
                return e.value
            prev, e = e, e.next
        raise KeyError(key)

    def __setitem__(self, key: K, value: V) -> None:
        self.put(key, value)

    def __getitem__(self, key: K) -> V:
        v = self.get(key, _VACIO)
        if v is _VACIO:
            raise KeyError(key)
        return v

    def __delitem__(self, key: K) -> None:
        self.remove(key)

    def __contains__(self, key: object) -> bool:
        try:
            return self._find(key, self._spread(hash(key))) is not None   # type: ignore[arg-type]
        except TypeError:
            return False

    def __len__(self) -> int:
        return self._n

    def __iter__(self) -> Iterator[K]:
        for head in self._buckets:
            e = head
            while e is not None:
                yield e.key
                e = e.next

    def items(self) -> Iterator[tuple[K, V]]:
        for head in self._buckets:
            e = head
            while e is not None:
                yield e.key, e.value
                e = e.next

    def values(self) -> Iterator[V]:
        for _, v in self.items():
            yield v

    def clear(self) -> None:
        self._buckets = [None] * 16
        self._n = 0

    @property
    def capacity(self) -> int:
        return len(self._buckets)

    @property
    def load_factor(self) -> float:
        return self._n / len(self._buckets)

    def longest_chain(self) -> int:
        """Largo de la cadena mas larga (diagnostico: cuanto colisiona la tabla)."""
        best = 0
        for head in self._buckets:
            n, e = 0, head
            while e is not None:
                n += 1
                e = e.next
            best = max(best, n)
        return best
