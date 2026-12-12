"""Pila LIFO.

Uso en AEGIS: DFS iterativo (sin recursion, asi un grafo profundo no revienta la pila de Python) y deshacer/volver en la navegacion del grafo del frontend.
push y pop son O(1) amortizado (arreglo dinamico).
"""
from __future__ import annotations

from typing import Generic, Iterable, Iterator, TypeVar

T = TypeVar("T")


class Stack(Generic[T]):
    __slots__ = ("_a",)

    def __init__(self, items: Iterable[T] = ()) -> None:
        self._a: list[T] = list(items)          # el ultimo elemento de la lista es el tope

    def push(self, value: T) -> None:
        self._a.append(value)

    def pop(self) -> T:
        if not self._a:
            raise IndexError("pop de una pila vacia")
        return self._a.pop()

    def peek(self) -> T:
        if not self._a:
            raise IndexError("peek de una pila vacia")
        return self._a[-1]

    def __len__(self) -> int:
        return len(self._a)

    def __bool__(self) -> bool:
        return bool(self._a)

    def __iter__(self) -> Iterator[T]:
        """Del tope hacia el fondo, sin consumir."""
        return iter(reversed(self._a))

    def clear(self) -> None:
        self._a.clear()
