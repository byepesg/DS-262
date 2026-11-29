"""Arreglo dinamico propio: capacidad que se duplica al llenarse.

No usa list.append ni ninguna estructura de alto nivel de Python para
crecer; el almacenamiento interno es un arreglo de tamaño fijo creado con
[None] * capacidad, igual que en el Quiz 03 de esta materia.
"""


class DynamicArray:
    def __init__(self, capacidad_inicial: int = 4):
        if capacidad_inicial < 1:
            capacidad_inicial = 1
        self._datos = [None] * capacidad_inicial
        self._tamano = 0

    def __len__(self) -> int:
        return self._tamano

    def esta_vacio(self) -> bool:
        return self._tamano == 0

    def obtener(self, indice: int):
        if not (0 <= indice < self._tamano):
            raise IndexError(f"indice {indice} fuera de rango (tamano={self._tamano})")
        return self._datos[indice]

    def establecer(self, indice: int, valor) -> None:
        if not (0 <= indice < self._tamano):
            raise IndexError(f"indice {indice} fuera de rango (tamano={self._tamano})")
        self._datos[indice] = valor

    def agregar(self, valor) -> None:
        """Agrega al final. O(1) amortizado: duplica la capacidad al llenarse."""
        if self._tamano == len(self._datos):
            self._redimensionar(max(1, len(self._datos) * 2))
        self._datos[self._tamano] = valor
        self._tamano += 1

    def quitar_ultimo(self):
        """Quita y devuelve el ultimo elemento. O(1) amortizado."""
        if self._tamano == 0:
            raise IndexError("quitar_ultimo() sobre arreglo vacio")
        self._tamano -= 1
        valor = self._datos[self._tamano]
        self._datos[self._tamano] = None
        if 0 < self._tamano <= len(self._datos) // 4:
            self._redimensionar(max(1, len(self._datos) // 2))
        return valor

    def _redimensionar(self, nueva_capacidad: int) -> None:
        nuevo = [None] * nueva_capacidad
        for i in range(self._tamano):
            nuevo[i] = self._datos[i]
        self._datos = nuevo

    def __iter__(self):
        for i in range(self._tamano):
            yield self._datos[i]
