"""Cache LRU = tabla hash + lista doblemente enlazada.

Uso en AEGIS: guardar en memoria las respuestas recientes y expulsar la MENOS usada. Es el primer nivel; Redis es el segundo.
La tabla hash lleva de clave a nodo en O(1); la lista ordena los nodos del mas al menos reciente. get y put mueven el nodo al frente en O(1) (sin recorrer) y,
si se supera la capacidad, se quita el ultimo nodo. get y put son O(1) (promedio, por la tabla hash). Opcional: TTL por entrada y un candado para usarlo desde varios hilos.
"""
from __future__ import annotations

import threading
import time
from typing import Any, Callable, Generic, Hashable, TypeVar

from .hashtable import HashTable
from .linked import DNode, DoublyLinkedList

K = TypeVar("K", bound=Hashable)
V = TypeVar("V")
_FALTA: Any = object()


class _Item(Generic[K, V]):
    __slots__ = ("key", "value", "expires")

    def __init__(self, key: K, value: V, expires: float | None) -> None:
        self.key = key
        self.value = value
        self.expires = expires


class LRUCache(Generic[K, V]):
    def __init__(self, capacity: int, *, ttl: float | None = None, clock: Callable[[], float] = time.monotonic,
                 on_evict: Callable[[K, V], None] | None = None, thread_safe: bool = False) -> None:
        if capacity < 1:
            raise ValueError("la capacidad debe ser >= 1")
        if ttl is not None and ttl <= 0:
            raise ValueError("el ttl debe ser > 0")
        self.capacity = capacity
        self._ttl = ttl
        self._clock = clock
        self._on_evict = on_evict
        self._table: HashTable[K, DNode[_Item[K, V]]] = HashTable()
        self._order: DoublyLinkedList[_Item[K, V]] = DoublyLinkedList()
        self._lock = threading.RLock() if thread_safe else None
        self.hits = self.misses = self.evictions = self.expirations = 0

    # -- utilidades ------------------------------------------------------
    def _expired(self, item: _Item[K, V]) -> bool:
        return item.expires is not None and self._clock() >= item.expires

    def _drop(self, node: DNode[_Item[K, V]]) -> _Item[K, V]:
        item = self._order.remove(node)
        self._table.remove(item.key)
        return item

    def _guard(self):
        return self._lock if self._lock is not None else _NoLock()

    # -- API -------------------------------------------------------------
    def get(self, key: K, default: Any = None) -> Any:
        with self._guard():
            node = self._table.get(key)
            if node is None:
                self.misses += 1
                return default
            if self._expired(node.value):
                self._drop(node)
                self.expirations += 1
                self.misses += 1
                return default
            self._order.move_to_front(node)
            self.hits += 1
            return node.value.value

    def put(self, key: K, value: V) -> None:
        with self._guard():
            expires = None if self._ttl is None else self._clock() + self._ttl
            node = self._table.get(key)
            if node is not None:
                node.value.value = value
                node.value.expires = expires
                self._order.move_to_front(node)
                return
            self._table.put(key, self._order.push_front(_Item(key, value, expires)))
            if len(self._order) > self.capacity:
                evicted = self._order.pop_back()
                self._table.remove(evicted.key)
                self.evictions += 1
                if self._on_evict is not None:
                    self._on_evict(evicted.key, evicted.value)

    def peek(self, key: K, default: Any = None) -> Any:
        """Lee SIN cambiar el orden de uso ni las estadisticas."""
        with self._guard():
            node = self._table.get(key)
            if node is None or self._expired(node.value):
                return default
            return node.value.value

    def delete(self, key: K) -> bool:
        with self._guard():
            node = self._table.get(key)
            if node is None:
                return False
            self._drop(node)
            return True

    def __contains__(self, key: object) -> bool:
        with self._guard():
            node = self._table.get(key)
            return node is not None and not self._expired(node.value)

    def __len__(self) -> int:
        return len(self._order)

    def clear(self) -> None:
        with self._guard():
            self._table.clear()
            self._order.clear()

    def keys_by_recency(self) -> list[K]:
        """Del mas al menos recientemente usado."""
        with self._guard():
            return [it.key for it in self._order]

    @property
    def hit_rate(self) -> float:
        total = self.hits + self.misses
        return self.hits / total if total else 0.0

    def stats(self) -> dict[str, float]:
        return {"tamano": len(self), "capacidad": self.capacity, "hits": self.hits, "misses": self.misses, "evicciones": self.evictions,
                "expiradas": self.expirations, "tasa_acierto": round(self.hit_rate, 4)}


class _NoLock:
    def __enter__(self) -> None:
        return None

    def __exit__(self, *a: object) -> None:
        return None
