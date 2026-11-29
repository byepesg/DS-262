"""Min-heap binario propio (sin heapq), usado por dijkstra() en graph.py.

Guarda pares (prioridad, valor) sobre un DynamicArray y mantiene el
invariante de heap con sift_up/sift_down. Permite prioridades repetidas
y valores repetidos (dijkstra lo usa con "eliminacion perezosa": al extraer
una entrada obsoleta, el llamador simplemente la descarta).
"""

from .dynamic_array import DynamicArray


class MinHeap:
    def __init__(self):
        self._datos = DynamicArray()

    def __len__(self) -> int:
        return len(self._datos)

    def esta_vacio(self) -> bool:
        return self._datos.esta_vacio()

    def insertar(self, prioridad, valor) -> None:
        """O(log n)."""
        self._datos.agregar((prioridad, valor))
        self._sift_up(len(self._datos) - 1)

    def extraer_minimo(self):
        """O(log n). Devuelve (prioridad, valor) con la menor prioridad."""
        if self.esta_vacio():
            raise IndexError("extraer_minimo() sobre heap vacio")
        n = len(self._datos)
        raiz = self._datos.obtener(0)
        ultimo = self._datos.quitar_ultimo()
        if n - 1 > 0:
            self._datos.establecer(0, ultimo)
            self._sift_down(0)
        return raiz

    def _padre(self, i: int) -> int:
        return (i - 1) // 2

    def _izquierdo(self, i: int) -> int:
        return 2 * i + 1

    def _derecho(self, i: int) -> int:
        return 2 * i + 2

    def _intercambiar(self, i: int, j: int) -> None:
        a, b = self._datos.obtener(i), self._datos.obtener(j)
        self._datos.establecer(i, b)
        self._datos.establecer(j, a)

    def _sift_up(self, i: int) -> None:
        while i > 0:
            p = self._padre(i)
            if self._datos.obtener(i)[0] < self._datos.obtener(p)[0]:
                self._intercambiar(i, p)
                i = p
            else:
                break

    def _sift_down(self, i: int) -> None:
        n = len(self._datos)
        while True:
            izq, der = self._izquierdo(i), self._derecho(i)
            menor = i
            if izq < n and self._datos.obtener(izq)[0] < self._datos.obtener(menor)[0]:
                menor = izq
            if der < n and self._datos.obtener(der)[0] < self._datos.obtener(menor)[0]:
                menor = der
            if menor == i:
                break
            self._intercambiar(i, menor)
            i = menor
