"""Pila (LIFO) construida sobre DynamicArray. Usada por dfs() en graph.py."""

from .dynamic_array import DynamicArray


class Stack:
    def __init__(self):
        self._datos = DynamicArray()

    def __len__(self) -> int:
        return len(self._datos)

    def esta_vacia(self) -> bool:
        return self._datos.esta_vacio()

    def apilar(self, valor) -> None:
        """O(1) amortizado."""
        self._datos.agregar(valor)

    def desapilar(self):
        """O(1) amortizado."""
        if self.esta_vacia():
            raise IndexError("desapilar() sobre pila vacia")
        return self._datos.quitar_ultimo()

    def tope(self):
        if self.esta_vacia():
            raise IndexError("tope() sobre pila vacia")
        return self._datos.obtener(len(self._datos) - 1)
