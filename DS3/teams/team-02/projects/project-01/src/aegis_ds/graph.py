"""Grafo dirigido y ponderado con lista de adyacencia, implementado desde
cero para AEGIS: representa el subgrafo de amenazas que la API trae de
Neo4j (tecnica -> tactica, grupo -> tecnica, tecnica -> mitigacion, etc.)
y lo recorre en memoria con BFS, DFS y Dijkstra.

No usa collections.deque, heapq ni ninguna libreria de grafos: BFS usa
LinkedQueue, DFS usa Stack, Dijkstra usa MinHeap (los tres de este mismo
paquete).

La lista de adyacencia es un dict: nodo -> DynamicArray de (vecino, peso).
Un dict es la estructura natural para "nodo -> su lista de vecinos" (es,
en esencia, una tabla hash); lo que se implementa desde cero aqui son los
ALGORITMOS de recorrido y las estructuras auxiliares que usan (cola, pila,
heap), no el indice superior nodo->vecinos.
"""

from .dynamic_array import DynamicArray
from .heap import MinHeap
from .queue import LinkedQueue
from .stack import Stack


class Graph:
    def __init__(self):
        self._adyacencia: dict = {}

    def __len__(self) -> int:
        return len(self._adyacencia)

    def agregar_nodo(self, nodo) -> None:
        """O(1) amortizado. Si el nodo ya existe, no hace nada."""
        if nodo not in self._adyacencia:
            self._adyacencia[nodo] = DynamicArray()

    def agregar_arista(self, origen, destino, peso: float = 1.0) -> None:
        """O(1) amortizado. Crea los nodos si no existian."""
        self.agregar_nodo(origen)
        self.agregar_nodo(destino)
        self._adyacencia[origen].agregar((destino, peso))

    def vecinos(self, nodo):
        """O(1) para obtener la referencia; iterar cuesta O(grado(nodo))."""
        if nodo not in self._adyacencia:
            raise KeyError(f"nodo desconocido: {nodo!r}")
        return self._adyacencia[nodo]

    def nodos(self):
        return self._adyacencia.keys()

    def bfs(self, inicio) -> list:
        """Recorrido por niveles. O(V + E). Usa LinkedQueue (FIFO)."""
        if inicio not in self._adyacencia:
            raise KeyError(f"nodo desconocido: {inicio!r}")
        visitados = {inicio}
        orden = []
        cola = LinkedQueue()
        cola.encolar(inicio)
        while not cola.esta_vacia():
            actual = cola.desencolar()
            orden.append(actual)
            for vecino, _peso in self.vecinos(actual):
                if vecino not in visitados:
                    visitados.add(vecino)
                    cola.encolar(vecino)
        return orden

    def dfs(self, inicio) -> list:
        """Recorrido en profundidad, iterativo. O(V + E). Usa Stack (LIFO)."""
        if inicio not in self._adyacencia:
            raise KeyError(f"nodo desconocido: {inicio!r}")
        visitados = set()
        orden = []
        pila = Stack()
        pila.apilar(inicio)
        while not pila.esta_vacia():
            actual = pila.desapilar()
            if actual in visitados:
                continue
            visitados.add(actual)
            orden.append(actual)
            # Apilar en orden inverso para visitar los vecinos en el orden
            # en que fueron agregados (coincide con una DFS recursiva).
            vecinos = list(self.vecinos(actual))
            for vecino, _peso in reversed(vecinos):
                if vecino not in visitados:
                    pila.apilar(vecino)
        return orden

    def dijkstra(self, inicio):
        """Camino mas corto desde `inicio` a todos los nodos alcanzables.

        O((V + E) log V) con el MinHeap propio. Solo valido con pesos no
        negativos (los pesos de AEGIS son severidades/costos, siempre >= 0).

        Devuelve (distancias, predecesores): dos dicts. `distancias[n]` es
        el costo minimo desde `inicio` hasta `n`; `predecesores[n]` es el
        nodo anterior a `n` en ese camino (None para `inicio` o nodos
        inalcanzables).
        """
        if inicio not in self._adyacencia:
            raise KeyError(f"nodo desconocido: {inicio!r}")
        distancias = {inicio: 0.0}
        predecesores = {inicio: None}
        visitados = set()

        heap = MinHeap()
        heap.insertar(0.0, inicio)

        while not heap.esta_vacio():
            dist_actual, actual = heap.extraer_minimo()
            if actual in visitados:
                continue  # entrada obsoleta (eliminacion perezosa)
            visitados.add(actual)

            for vecino, peso in self.vecinos(actual):
                if peso < 0:
                    raise ValueError("dijkstra() no admite pesos negativos")
                nueva_dist = dist_actual + peso
                if vecino not in distancias or nueva_dist < distancias[vecino]:
                    distancias[vecino] = nueva_dist
                    predecesores[vecino] = actual
                    heap.insertar(nueva_dist, vecino)

        return distancias, predecesores

    def camino_mas_corto(self, inicio, fin):
        """Reconstruye el camino inicio->fin a partir de dijkstra(). O(V)."""
        distancias, predecesores = self.dijkstra(inicio)
        if fin not in distancias:
            return None, float("inf")
        camino = []
        nodo = fin
        while nodo is not None:
            camino.append(nodo)
            nodo = predecesores[nodo]
        camino.reverse()
        return camino, distancias[fin]
