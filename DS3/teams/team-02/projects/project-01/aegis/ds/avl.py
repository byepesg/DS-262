"""Arbol binario de busqueda AUTOBALANCEADO (AVL).

Uso en AEGIS: indexar CVEs por puntaje de riesgo para consultas por rango ("todas entre 9.0 y 10"). Muchos CVEs comparten puntaje, asi que cada nodo guarda la LISTA de valores de su clave.
Invariante AVL: en todo nodo, las alturas de sus dos subarboles difieren como maximo en 1; las rotaciones lo restauran tras insertar o borrar. Resultado: altura <= 1.44 log2(n),
asi que buscar, insertar y borrar son O(log n) incluso con claves ya ordenadas (un arbol sin balancear degeneraria en una lista, O(n)). Consulta por rango: O(log n + k), k = resultados.
"""
from __future__ import annotations

from typing import Any, Generic, Iterator, TypeVar

from .stack import Stack

K = TypeVar("K")
V = TypeVar("V")


class _Node(Generic[K, V]):
    __slots__ = ("key", "values", "left", "right", "height")

    def __init__(self, key: K, value: V) -> None:
        self.key = key
        self.values: list[V] = [value]
        self.left: _Node[K, V] | None = None
        self.right: _Node[K, V] | None = None
        self.height = 1


def _h(n: "_Node[Any, Any] | None") -> int:
    return n.height if n is not None else 0


def _update(n: "_Node[Any, Any]") -> None:
    n.height = 1 + max(_h(n.left), _h(n.right))


def _balance(n: "_Node[Any, Any]") -> int:
    return _h(n.left) - _h(n.right)


def _rot_right(y: "_Node[K, V]") -> "_Node[K, V]":
    x = y.left
    assert x is not None
    y.left, x.right = x.right, y
    _update(y)
    _update(x)
    return x


def _rot_left(x: "_Node[K, V]") -> "_Node[K, V]":
    y = x.right
    assert y is not None
    x.right, y.left = y.left, x
    _update(x)
    _update(y)
    return y


def _rebalance(n: "_Node[K, V]") -> "_Node[K, V]":
    _update(n)
    b = _balance(n)
    if b > 1:                                         # pesado a la izquierda
        assert n.left is not None
        if _balance(n.left) < 0:                      # caso izquierda-derecha: primero rotacion doble
            n.left = _rot_left(n.left)
        return _rot_right(n)
    if b < -1:                                        # pesado a la derecha
        assert n.right is not None
        if _balance(n.right) > 0:                     # caso derecha-izquierda
            n.right = _rot_right(n.right)
        return _rot_left(n)
    return n


class AVLTree(Generic[K, V]):
    def __init__(self) -> None:
        self._root: _Node[K, V] | None = None
        self._n = 0                                   # cantidad de VALORES (no de claves distintas)

    # -- insercion -------------------------------------------------------
    def insert(self, key: K, value: V) -> None:
        self._root = self._insert(self._root, key, value)
        self._n += 1

    def _insert(self, node: "_Node[K, V] | None", key: K, value: V) -> "_Node[K, V]":
        if node is None:
            return _Node(key, value)
        if key < node.key:                            # type: ignore[operator]
            node.left = self._insert(node.left, key, value)
        elif key > node.key:                          # type: ignore[operator]
            node.right = self._insert(node.right, key, value)
        else:
            node.values.append(value)
            return node
        return _rebalance(node)

    # -- consulta --------------------------------------------------------
    def search(self, key: K) -> list[V]:
        """Valores de la clave (lista vacia si no esta). O(log n)."""
        node = self._root
        while node is not None:
            if key < node.key:                        # type: ignore[operator]
                node = node.left
            elif key > node.key:                      # type: ignore[operator]
                node = node.right
            else:
                return list(node.values)
        return []

    def __contains__(self, key: object) -> bool:
        return bool(self.search(key))                 # type: ignore[arg-type]

    def min_key(self) -> K:
        if self._root is None:
            raise ValueError("arbol vacio")
        node = self._root
        while node.left is not None:
            node = node.left
        return node.key

    def max_key(self) -> K:
        if self._root is None:
            raise ValueError("arbol vacio")
        node = self._root
        while node.right is not None:
            node = node.right
        return node.key

    def range(self, lo: K | None = None, hi: K | None = None, *, include_lo: bool = True, include_hi: bool = True) -> Iterator[tuple[K, V]]:
        """Pares (clave, valor) con lo <= clave <= hi, EN ORDEN, en O(log n + k). `None` = sin limite. Iterativo (pila propia)."""
        stack: Stack[_Node[K, V]] = Stack()
        node = self._root
        while stack or node is not None:
            while node is not None:
                if lo is not None and (node.key < lo or (node.key == lo and not include_lo)):   # type: ignore[operator]
                    node = node.right                 # este nodo y todo su subarbol izquierdo quedan por debajo del rango
                else:
                    stack.push(node)
                    node = node.left
            if not stack:
                return
            node = stack.pop()
            if hi is not None and (node.key > hi or (node.key == hi and not include_hi)):       # type: ignore[operator]
                return                                # en orden ascendente, todo lo que sigue es mayor
            for v in node.values:
                yield node.key, v
            node = node.right

    def __iter__(self) -> Iterator[tuple[K, V]]:
        return self.range()

    def __len__(self) -> int:
        return self._n

    @property
    def height(self) -> int:
        return _h(self._root)

    # -- borrado ---------------------------------------------------------
    def delete(self, key: K) -> int:
        """Borra la clave con TODOS sus valores; devuelve cuantos valores se quitaron. O(log n)."""
        removed = [0]
        self._root = self._delete(self._root, key, None, removed)
        self._n -= removed[0]
        return removed[0]

    def discard(self, key: K, value: V) -> bool:
        """Quita UNA aparicion de (clave, valor). Si la clave se queda sin valores, el nodo se elimina."""
        node = self._root
        while node is not None and node.key != key:
            node = node.left if key < node.key else node.right        # type: ignore[operator]
        if node is None or value not in node.values:
            return False
        node.values.remove(value)
        self._n -= 1
        if not node.values:
            self._root = self._delete(self._root, key, None, [0])
        return True

    def _delete(self, node: "_Node[K, V] | None", key: K, _unused: Any, removed: list[int]) -> "_Node[K, V] | None":
        if node is None:
            return None
        if key < node.key:                            # type: ignore[operator]
            node.left = self._delete(node.left, key, None, removed)
        elif key > node.key:                          # type: ignore[operator]
            node.right = self._delete(node.right, key, None, removed)
        else:
            if node.values and not removed[0]:
                removed[0] = len(node.values)
            if node.left is None:
                return node.right
            if node.right is None:
                return node.left
            succ = node.right                         # dos hijos: se reemplaza por el sucesor en orden (minimo del subarbol derecho)
            while succ.left is not None:
                succ = succ.left
            node.key, node.values = succ.key, succ.values
            node.right = self._delete_min(node.right)
        return _rebalance(node)

    def _delete_min(self, node: "_Node[K, V]") -> "_Node[K, V] | None":
        if node.left is None:
            return node.right
        node.left = self._delete_min(node.left)
        return _rebalance(node)

    # -- verificacion (para pruebas) ------------------------------------
    def validate(self) -> bool:
        """True si se cumplen el orden BST, las alturas guardadas, el balance AVL y el conteo de valores."""
        total = [0]

        def rec(n: "_Node[K, V] | None", lo: Any, hi: Any) -> int:
            if n is None:
                return 0
            if (lo is not None and not n.key > lo) or (hi is not None and not n.key < hi):     # type: ignore[operator]
                raise AssertionError("orden BST roto")
            if not n.values:
                raise AssertionError("nodo sin valores")
            total[0] += len(n.values)
            hl, hr = rec(n.left, lo, n.key), rec(n.right, n.key, hi)
            if abs(hl - hr) > 1:
                raise AssertionError("desbalance AVL")
            if n.height != 1 + max(hl, hr):
                raise AssertionError("altura guardada incorrecta")
            return 1 + max(hl, hr)

        try:
            rec(self._root, None, None)
        except AssertionError:
            return False
        return total[0] == self._n
