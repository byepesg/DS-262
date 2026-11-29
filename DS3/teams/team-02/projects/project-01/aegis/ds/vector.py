"""Vectores numericos y similitud coseno sobre arreglos contiguos.

Uso en AEGIS: embeddings y similitud coseno al fusionar resultados. Se guardan en `array('d')` (doubles contiguos en memoria, 8 bytes por componente) y NO en una lista de objetos float,
lo que ahorra memoria y mejora la localidad. Producto punto, norma y coseno son O(d), d = dimensiones (la norma se calcula una sola vez por vector y se reutiliza, asi un coseno cuesta una pasada). La busqueda de los k mas parecidos entre n vectores es O(n d + n log k).
"""
from __future__ import annotations

import math
from array import array
from typing import Iterable, Iterator, Sequence

from .heap import top_k


class Vector:
    __slots__ = ("_a", "_norm")

    def __init__(self, values: Iterable[float]) -> None:
        self._a = array("d", values)
        self._norm: float | None = None               # se calcula la primera vez y se reutiliza: el vector es inmutable
        if any(x != x or x in (math.inf, -math.inf) for x in self._a):
            raise ValueError("el vector no admite NaN ni infinitos")

    def __len__(self) -> int:
        return len(self._a)

    def __getitem__(self, i: int) -> float:
        return self._a[i]

    def __iter__(self) -> Iterator[float]:
        return iter(self._a)

    def __eq__(self, other: object) -> bool:
        return isinstance(other, Vector) and self._a == other._a

    def __repr__(self) -> str:
        return f"Vector({list(self._a[:4])}{'...' if len(self._a) > 4 else ''}, d={len(self._a)})"

    def tolist(self) -> list[float]:
        return self._a.tolist()

    def _check(self, other: "Vector") -> None:
        if len(self._a) != len(other._a):
            raise ValueError(f"dimensiones distintas: {len(self._a)} vs {len(other._a)}")

    def dot(self, other: "Vector") -> float:
        self._check(other)
        total = 0.0
        for x, y in zip(self._a, other._a):
            total += x * y
        return total

    def norm(self) -> float:
        if self._norm is None:
            self._norm = math.sqrt(self.dot(self))
        return self._norm

    def cosine(self, other: "Vector") -> float:
        """Coseno del angulo entre ambos, en [-1, 1]. Falla con un vector nulo (el angulo no esta definido)."""
        d = self.dot(other)
        n = self.norm() * other.norm()
        if n == 0.0:
            raise ValueError("el coseno no esta definido para un vector nulo")
        return max(-1.0, min(1.0, d / n))             # recorta el error de redondeo


def top_k_cosine(query: Vector, rows: Sequence[Vector], k: int) -> list[tuple[int, float]]:
    """Los k vectores de `rows` mas parecidos a `query`, como (indice, coseno), del mejor al peor. Usa el top-k con heap."""
    scored = ((i, query.cosine(v)) for i, v in enumerate(rows))
    return top_k(scored, k, key=lambda p: p[1])
