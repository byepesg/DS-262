"""Dijkstra "ingenuo": en vez de MinHeap, busca el minimo con un recorrido
lineal sobre las distancias no visitadas. O(V^2) en vez de O((V+E) log V).
Sirve como punto de comparacion para el benchmark.
"""


def dijkstra_naive(graph, inicio):
    distancias = {inicio: 0.0}
    visitados = set()
    nodos = set(graph.nodos())

    while True:
        candidato = None
        mejor = float("inf")
        for n in nodos:
            if n not in visitados and distancias.get(n, float("inf")) < mejor:
                candidato = n
                mejor = distancias[n]
        if candidato is None:
            break
        visitados.add(candidato)
        for vecino, peso in graph.vecinos(candidato):
            nueva = distancias[candidato] + peso
            if nueva < distancias.get(vecino, float("inf")):
                distancias[vecino] = nueva

    return distancias
