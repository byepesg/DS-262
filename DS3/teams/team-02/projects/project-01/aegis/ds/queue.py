"""Cola FIFO sobre lista enlazada simple (con cabeza y cola).

Uso en AEGIS: pipeline de ingesta (findings de Wazuh esperando ser procesados, en orden de llegada) y BFS.
enqueue y dequeue son O(1) en el peor caso; a diferencia de `list.pop(0)`, que desplaza todos los elementos (O(n)).
"""
from __future__ import annotations

from typing import Generic, Iterable, Iterator, TypeVar

T = TypeVar("T")


class _QNode(Generic[T]):
    __slots__ = ("value", "next")

    def __init__(self, value: T) -> None:
        self.value = value
        self.next: _QNode[T] | None = None


class Queue(Generic[T]):
    __slots__ = ("_head", "_tail", "_n")

    def __init__(self, items: Iterable[T] = ()) -> None:
        self._head: _QNode[T] | None = None
        self._tail: _QNode[T] | None = None
        self._n = 0
        for x in items:
            self.enqueue(x)

    def enqueue(self, value: T) -> None:
        node = _QNode(value)
        if self._tail is None:
            self._head = self._tail = node
        else:
            self._tail.next = node
            self._tail = node
        self._n += 1

    def dequeue(self) -> T:
        if self._head is None:
            raise IndexError("dequeue de una cola vacia")
        node = self._head
        self._head = node.next
        if self._head is None:
            self._tail = None
        self._n -= 1
        return node.value

    def peek(self) -> T:
        if self._head is None:
            raise IndexError("peek de una cola vacia")
        return self._head.value

    def __len__(self) -> int:
        return self._n

    def __bool__(self) -> bool:
        return self._n > 0

    def __iter__(self) -> Iterator[T]:
        """Recorre del primero al ultimo SIN consumir la cola."""
        node = self._head
        while node is not None:
            yield node.value
            node = node.next

    def clear(self) -> None:
        self._head = self._tail = None
        self._n = 0
