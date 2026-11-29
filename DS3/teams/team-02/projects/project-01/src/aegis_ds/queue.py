"""Cola (FIFO) con lista enlazada propia (nodos con next). Usada por bfs()."""


class _Nodo:
    __slots__ = ("valor", "siguiente")

    def __init__(self, valor):
        self.valor = valor
        self.siguiente = None


class LinkedQueue:
    def __init__(self):
        self._cabeza = None
        self._cola = None
        self._tamano = 0

    def __len__(self) -> int:
        return self._tamano

    def esta_vacia(self) -> bool:
        return self._tamano == 0

    def encolar(self, valor) -> None:
        """O(1): se agrega al final via el puntero _cola."""
        nodo = _Nodo(valor)
        if self._cola is None:
            self._cabeza = self._cola = nodo
        else:
            self._cola.siguiente = nodo
            self._cola = nodo
        self._tamano += 1

    def desencolar(self):
        """O(1): se quita del frente via el puntero _cabeza."""
        if self._cabeza is None:
            raise IndexError("desencolar() sobre cola vacia")
        nodo = self._cabeza
        self._cabeza = nodo.siguiente
        if self._cabeza is None:
            self._cola = None
        self._tamano -= 1
        return nodo.valor
