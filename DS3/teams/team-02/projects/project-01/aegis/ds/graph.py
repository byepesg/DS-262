"""Grafo dirigido y ponderado (lista de adyacencia) con BFS, DFS, caminos y Dijkstra.

Uso en AEGIS: el subgrafo de amenazas que se trae de Neo4j para razonar sobre una alerta (las amenazas SON relaciones: grupo usa tecnica, tecnica explota CVE).
Una lista de adyacencia ocupa O(V + E) y es la eleccion natural para grafos DISPERSOS como este. Agregar una arista es O(1); recorrer, O(V + E).
 - BFS (con la Cola propia): todo lo que esta a 1, 2 o 3 saltos, por niveles, lo mas cercano primero.      O(V + E)
 - DFS (con la Pila propia, iterativo): sigue un camino hasta el fondo; sirve para reconstruir cadenas.    O(V + E)
 - all_paths: caminos simples entre dos nodos con tope de largo (cadenas de ataque).                       O(caminos x largo)
 - Dijkstra (con el Heap propio): camino de menor costo; los pesos NO pueden ser negativos.               O((V + E) log V)
"""
from __future__ import annotations

from typing import Any, Hashable, Iterator

from .heap import PriorityQueue
from .queue import Queue
from .stack import Stack

Node = Hashable


class Edge:
    __slots__ = ("to", "weight", "label")

    def __init__(self, to: Node, weight: float = 1.0, label: Any = None) -> None:
        self.to = to
        self.weight = weight
        self.label = label

    def __repr__(self) -> str:
        return f"Edge(to={self.to!r}, weight={self.weight}, label={self.label!r})"


class Graph:
    def __init__(self, *, directed: bool = True) -> None:
        self.directed = directed
        self._adj: dict[Node, list[Edge]] = {}
        self._m = 0                                   # aristas LOGICAS (una no dirigida cuenta 1)

    # -- construccion ----------------------------------------------------
    def add_node(self, n: Node) -> None:
        self._adj.setdefault(n, [])

    def add_edge(self, u: Node, v: Node, weight: float = 1.0, label: Any = None) -> None:
        if weight != weight:
            raise ValueError("el peso no puede ser NaN")
        self.add_node(u)
        self.add_node(v)
        self._adj[u].append(Edge(v, weight, label))
        if not self.directed and u != v:
            self._adj[v].append(Edge(u, weight, label))
        self._m += 1

    def remove_edge(self, u: Node, v: Node) -> int:
        """Quita TODAS las aristas paralelas u->v (y v->u si es no dirigido). Devuelve cuantas aristas logicas se quitaron."""
        if u not in self._adj or v not in self._adj:
            return 0
        antes = len(self._adj[u])
        self._adj[u] = [e for e in self._adj[u] if e.to != v]
        quitadas = antes - len(self._adj[u])
        if not self.directed and u != v:
            self._adj[v] = [e for e in self._adj[v] if e.to != u]
        self._m -= quitadas
        return quitadas

    # -- consulta --------------------------------------------------------
    def has_node(self, n: Node) -> bool:
        return n in self._adj

    def has_edge(self, u: Node, v: Node) -> bool:
        return any(e.to == v for e in self._adj.get(u, ()))

    def neighbors(self, u: Node) -> list[Edge]:
        if u not in self._adj:
            raise KeyError(u)
        return list(self._adj[u])

    def nodes(self) -> list[Node]:
        return list(self._adj)

    def edges(self) -> Iterator[tuple[Node, Node, float, Any]]:
        """Aristas como (origen, destino, peso, etiqueta). En un grafo NO dirigido cada arista aparece en ambos sentidos (u->v y v->u)."""
        for u, lst in self._adj.items():
            for e in lst:
                yield u, e.to, e.weight, e.label

    @property
    def num_nodes(self) -> int:
        return len(self._adj)

    @property
    def num_edges(self) -> int:
        return self._m

    def out_degree(self, u: Node) -> int:
        return len(self.neighbors(u))

    def in_degree(self, v: Node) -> int:
        """O(V + E): no se guarda el grado de entrada."""
        if v not in self._adj:
            raise KeyError(v)
        return sum(1 for lst in self._adj.values() for e in lst if e.to == v)

    # -- BFS -------------------------------------------------------------
    def bfs(self, start: Node, max_depth: int | None = None) -> Iterator[tuple[Node, int]]:
        """Nodos alcanzables como (nodo, profundidad), por niveles. `max_depth=2` limita a 2 saltos. Cada nodo se visita una vez."""
        if start not in self._adj:
            raise KeyError(start)
        if max_depth is not None and max_depth < 0:
            raise ValueError("max_depth no puede ser negativo")
        seen = {start}
        q: Queue[tuple[Node, int]] = Queue([(start, 0)])
        while q:
            node, d = q.dequeue()
            yield node, d
            if max_depth is not None and d >= max_depth:
                continue
            for e in self._adj[node]:
                if e.to not in seen:
                    seen.add(e.to)
                    q.enqueue((e.to, d + 1))

    def bfs_parents(self, start: Node, max_depth: int | None = None) -> dict[Node, Node | None]:
        """Arbol BFS como {nodo: padre} (el inicio tiene padre None): sirve para reconstruir el camino mas corto en SALTOS."""
        if start not in self._adj:
            raise KeyError(start)
        parent: dict[Node, Node | None] = {start: None}
        q: Queue[tuple[Node, int]] = Queue([(start, 0)])
        while q:
            node, d = q.dequeue()
            if max_depth is not None and d >= max_depth:
                continue
            for e in self._adj[node]:
                if e.to not in parent:
                    parent[e.to] = node
                    q.enqueue((e.to, d + 1))
        return parent

    # -- DFS -------------------------------------------------------------
    def dfs(self, start: Node) -> Iterator[Node]:
        """Recorrido en profundidad (preorden) iterativo con la pila propia; sin recursion, asi un grafo muy profundo no revienta la pila de Python."""
        if start not in self._adj:
            raise KeyError(start)
        seen: set[Node] = set()
        stack: Stack[Node] = Stack([start])
        while stack:
            node = stack.pop()
            if node in seen:
                continue
            seen.add(node)
            yield node
            for e in reversed(self._adj[node]):       # al reves: el primer vecino se visita primero
                if e.to not in seen:
                    stack.push(e.to)

    def all_paths(self, start: Node, goal: Node, *, max_len: int | None = None, max_paths: int | None = None) -> Iterator[list[Node]]:
        """Caminos SIMPLES (sin repetir nodos) de `start` a `goal` por DFS con retroceso, sin recursion. `max_len` = maximo de aristas."""
        if start not in self._adj:
            raise KeyError(start)
        if goal not in self._adj:
            raise KeyError(goal)
        found = 0
        path: list[Node] = [start]
        on_path = {start}
        stack: Stack[int] = Stack([0])                # por cada nodo del camino: indice del siguiente vecino a probar
        while stack:
            node = path[-1]
            if node == goal and len(path) > 1 or (node == goal and start == goal):
                found += 1
                yield list(path)
                if max_paths is not None and found >= max_paths:
                    return
                stack.pop()
                on_path.discard(path.pop())
                continue
            i = stack.pop()
            nbrs = self._adj[node]
            if (max_len is not None and len(path) - 1 >= max_len) or i >= len(nbrs):
                on_path.discard(path.pop())           # retrocede
                continue
            stack.push(i + 1)
            nxt = nbrs[i].to
            if nxt not in on_path:
                path.append(nxt)
                on_path.add(nxt)
                stack.push(0)

    # -- Dijkstra --------------------------------------------------------
    def dijkstra(self, start: Node, target: Node | None = None) -> tuple[dict[Node, float], dict[Node, Node | None]]:
        """Distancias minimas desde `start` y el arbol de padres. Con `target` se detiene en cuanto lo fija. Pesos negativos -> ValueError.
        Usa el heap propio con borrado perezoso (una entrada vieja se descarta al sacarla)."""
        if start not in self._adj:
            raise KeyError(start)
        dist: dict[Node, float] = {start: 0.0}
        prev: dict[Node, Node | None] = {start: None}
        done: set[Node] = set()
        pq: PriorityQueue[Node] = PriorityQueue([(start, 0.0)])
        while pq:
            node, d = pq.pop_with_priority()
            if node in done:
                continue                              # entrada obsoleta (ya se fijo con una distancia menor)
            done.add(node)
            if node == target:
                break
            for e in self._adj[node]:
                if e.weight < 0:
                    raise ValueError("Dijkstra no admite pesos negativos")
                nd = d + e.weight
                if e.to not in done and (e.to not in dist or nd < dist[e.to]):
                    dist[e.to] = nd
                    prev[e.to] = node
                    pq.push(e.to, nd)
        return dist, prev

    def shortest_path(self, start: Node, goal: Node) -> tuple[float, list[Node]] | None:
        """(costo, camino) de menor costo, o None si `goal` no es alcanzable."""
        if goal not in self._adj:
            raise KeyError(goal)
        dist, prev = self.dijkstra(start, goal)
        if goal not in dist:
            return None
        path: list[Node] = []
        cur: Node | None = goal
        while cur is not None:
            path.append(cur)
            cur = prev[cur]
        path.reverse()
        return dist[goal], path
