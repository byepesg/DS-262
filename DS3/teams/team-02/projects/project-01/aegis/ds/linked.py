"""Lista doblemente enlazada con centinelas.

Es la mitad del cache LRU: mover un nodo al frente o quitar el ultimo cuesta O(1) porque cada nodo conoce a su vecino de ambos lados (sin recorrer la lista).
Operaciones: push_front / push_back / remove / move_to_front / pop_back, todas O(1). Recorrer es O(n).
"""
from __future__ import annotations

from typing import Generic, Iterator, TypeVar

T = TypeVar("T")


class DNode(Generic[T]):
    """Nodo de la lista. `prev is None` significa que el nodo NO esta enlazado a ninguna lista."""

    __slots__ = ("value", "prev", "next")

    def __init__(self, value: T) -> None:
        self.value = value
        self.prev: DNode[T] | None = None
        self.next: DNode[T] | None = None


class DoublyLinkedList(Generic[T]):
    def __init__(self) -> None:
        self._head: DNode[T] = DNode(None)  # type: ignore[arg-type]   # centinela: nunca guarda datos
        self._tail: DNode[T] = DNode(None)  # type: ignore[arg-type]
        self._head.next = self._tail
        self._tail.prev = self._head
        self._n = 0

    # -- enlace interno --------------------------------------------------
    def _link_after(self, anchor: DNode[T], node: DNode[T]) -> None:
        nxt = anchor.next
        assert nxt is not None
        node.prev, node.next = anchor, nxt
        anchor.next = node
        nxt.prev = node

    def _unlink(self, node: DNode[T]) -> None:
        if node.prev is None or node.next is None:
            raise ValueError("el nodo no esta enlazado a esta lista")
        node.prev.next = node.next
        node.next.prev = node.prev
        node.prev = node.next = None

    # -- API -------------------------------------------------------------
    def __len__(self) -> int:
        return self._n

    def push_front(self, value: T) -> DNode[T]:
        node = DNode(value)
        self._link_after(self._head, node)
        self._n += 1
        return node

    def push_back(self, value: T) -> DNode[T]:
        node = DNode(value)
        assert self._tail.prev is not None
        self._link_after(self._tail.prev, node)
        self._n += 1
        return node

    def remove(self, node: DNode[T]) -> T:
        """Quita `node` (que debe pertenecer a la lista) y devuelve su valor. O(1)."""
        self._unlink(node)
        self._n -= 1
        return node.value

    def move_to_front(self, node: DNode[T]) -> None:
        """Lo lleva al frente sin cambiar el tamano. O(1)."""
        self._unlink(node)
        self._link_after(self._head, node)

    def pop_back(self) -> T:
        if self._n == 0:
            raise IndexError("pop_back de una lista vacia")
        node = self._tail.prev
        assert node is not None
        return self.remove(node)

    def peek_front(self) -> T:
        if self._n == 0:
            raise IndexError("peek_front de una lista vacia")
        assert self._head.next is not None
        return self._head.next.value

    def peek_back(self) -> T:
        if self._n == 0:
            raise IndexError("peek_back de una lista vacia")
        assert self._tail.prev is not None
        return self._tail.prev.value

    def __iter__(self) -> Iterator[T]:
        node = self._head.next
        while node is not None and node is not self._tail:
            yield node.value
            node = node.next

    def clear(self) -> None:
        node = self._head.next
        while node is not None and node is not self._tail:
            nxt = node.next
            node.prev = node.next = None
            node = nxt
        self._head.next = self._tail
        self._tail.prev = self._head
        self._n = 0
