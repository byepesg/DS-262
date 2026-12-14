"""Union-Find (conjuntos disjuntos) con compresion de caminos y union por tamano.
Uso en AEGIS: agrupar hallazgos de Wazuh en incidentes (dos hallazgos que comparten IP o usuario dentro de una ventana quedan en el mismo conjunto).
find/union son O(alpha(n)) amortizado (practicamente constante). Sin recursion: find es iterativo, asi que una cadena de 100 000 uniones no revienta la pila."""
from __future__ import annotations

from typing import Generic, Hashable, Iterable, TypeVar

T = TypeVar("T", bound=Hashable)


class UnionFind(Generic[T]):
    __slots__ = ("_padre", "_tam", "_n_conjuntos")

    def __init__(self, elementos: Iterable[T] = ()) -> None:
        self._padre: dict[T, T] = {}
        self._tam: dict[T, int] = {}
        self._n_conjuntos = 0
        for e in elementos:
            self.agregar(e)

    def agregar(self, e: T) -> None:
        if e not in self._padre:
            self._padre[e] = e
            self._tam[e] = 1
            self._n_conjuntos += 1

    def __len__(self) -> int:
        return len(self._padre)

    def __contains__(self, e: object) -> bool:
        return e in self._padre

    @property
    def n_conjuntos(self) -> int:
        return self._n_conjuntos

    def find(self, e: T) -> T:
        if e not in self._padre:
            raise KeyError(e)
        raiz = e
        while self._padre[raiz] != raiz:
            raiz = self._padre[raiz]
        while self._padre[e] != raiz:                      # compresion: todos los del camino apuntan a la raiz
            self._padre[e], e = raiz, self._padre[e]
        return raiz

    def union(self, a: T, b: T) -> bool:
        """Une los conjuntos de a y b (los crea si no existen). True si estaban separados."""
        self.agregar(a)
        self.agregar(b)
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return False
        if self._tam[ra] < self._tam[rb]:
            ra, rb = rb, ra
        self._padre[rb] = ra
        self._tam[ra] += self._tam[rb]
        self._n_conjuntos -= 1
        return True

    def conectados(self, a: T, b: T) -> bool:
        return self.find(a) == self.find(b)

    def tamano(self, e: T) -> int:
        return self._tam[self.find(e)]

    def conjuntos(self) -> list[list[T]]:
        """Los conjuntos, cada uno con sus elementos en el orden en que se agregaron."""
        grupos: dict[T, list[T]] = {}
        for e in self._padre:
            grupos.setdefault(self.find(e), []).append(e)
        return list(grupos.values())
