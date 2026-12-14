"""Trie (arbol de prefijos) para autocompletar.

Uso en AEGIS: sugerir tecnicas, grupos y CVEs mientras el analista escribe. Las claves se NORMALIZAN (minusculas y sin tildes) para que "inyeccion" encuentre "Inyección".
Buscar un prefijo cuesta O(m) (m = largo del prefijo), sin importar cuantas palabras haya; recorrer los candidatos agrega O(nodos visitados). Los resultados salen en orden alfabetico.
Insertar y borrar son O(m) (el borrado poda las ramas que quedan vacias).
"""
from __future__ import annotations

import unicodedata
from typing import Any, Iterator

from .stack import Stack


def normalizar(texto: str) -> str:
    """Minusculas (casefold) y sin marcas diacriticas: 'Ejecución' -> 'ejecucion'."""
    return "".join(c for c in unicodedata.normalize("NFD", texto.casefold()) if not unicodedata.combining(c))


class _TNode:
    __slots__ = ("children", "end", "original", "payload")

    def __init__(self) -> None:
        self.children: dict[str, _TNode] = {}
        self.end = False
        self.original: str = ""
        self.payload: Any = None


class Trie:
    def __init__(self) -> None:
        self._root = _TNode()
        self._n = 0

    def _walk(self, norm: str) -> "_TNode | None":
        node = self._root
        for ch in norm:
            node = node.children.get(ch)            # type: ignore[assignment]
            if node is None:
                return None
        return node

    def insert(self, word: str, payload: Any = None) -> None:
        norm = normalizar(word.strip())
        if not norm:
            raise ValueError("la palabra no puede estar vacia")
        node = self._root
        for ch in norm:
            nxt = node.children.get(ch)
            if nxt is None:
                nxt = node.children[ch] = _TNode()
            node = nxt
        if not node.end:
            self._n += 1
        node.end, node.original, node.payload = True, word.strip(), payload

    def contains(self, word: str) -> bool:
        node = self._walk(normalizar(word.strip()))
        return node is not None and node.end

    __contains__ = contains

    def get(self, word: str, default: Any = None) -> Any:
        node = self._walk(normalizar(word.strip()))
        return node.payload if node is not None and node.end else default

    def starts_with(self, prefix: str) -> bool:
        return self._walk(normalizar(prefix.strip())) is not None

    def autocomplete(self, prefix: str, limit: int = 10) -> list[tuple[str, Any]]:
        """Hasta `limit` palabras que empiezan por `prefix`, en orden alfabetico, como (texto original, payload). Se detiene en cuanto junta `limit`."""
        if limit < 0:
            raise ValueError("limit no puede ser negativo")
        start = self._walk(normalizar(prefix.strip()))
        out: list[tuple[str, Any]] = []
        if start is None or limit == 0:
            return out
        stack: Stack[_TNode] = Stack([start])
        while stack and len(out) < limit:
            node = stack.pop()
            if node.end:
                out.append((node.original, node.payload))
            for ch in sorted(node.children, reverse=True):       # se apilan al reves para sacar primero la letra menor
                stack.push(node.children[ch])
        return out

    def delete(self, word: str) -> bool:
        norm = normalizar(word.strip())
        path: list[tuple[_TNode, str]] = []
        node = self._root
        for ch in norm:
            nxt = node.children.get(ch)
            if nxt is None:
                return False
            path.append((node, ch))
            node = nxt
        if not node.end:
            return False
        node.end, node.original, node.payload = False, "", None
        self._n -= 1
        while path and not node.end and not node.children:      # poda hacia arriba las ramas vacias
            parent, ch = path.pop()
            del parent.children[ch]
            node = parent
        return True

    def __len__(self) -> int:
        return self._n

    def words(self) -> Iterator[str]:
        for w, _ in self.autocomplete("", limit=self._n):
            yield w
