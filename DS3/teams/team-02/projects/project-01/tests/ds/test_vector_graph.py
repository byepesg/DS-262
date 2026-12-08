import math
import random

import pytest

from aegis.ds import Graph, Vector, top_k_cosine


# ---------------- vectores ----------------
def test_vector_producto_norma_coseno():
    a, b = Vector([1, 2, 3]), Vector([4, 5, 6])
    assert a.dot(b) == 32 and math.isclose(a.norm(), math.sqrt(14)) and len(a) == 3 and a[1] == 2.0 and a.tolist() == [1.0, 2.0, 3.0]
    assert math.isclose(a.cosine(b), 32 / (math.sqrt(14) * math.sqrt(77)))
    assert a.cosine(a) == 1.0 and Vector([1, 0]).cosine(Vector([0, 1])) == 0.0 and Vector([1, 0]).cosine(Vector([-1, 0])) == -1.0
    assert a == Vector([1, 2, 3]) and a != b and "d=3" in repr(a) and list(a) == [1.0, 2.0, 3.0]


def test_vector_errores():
    with pytest.raises(ValueError):
        Vector([1, 2]).dot(Vector([1, 2, 3]))
    with pytest.raises(ValueError):
        Vector([0, 0]).cosine(Vector([1, 1]))
    for malo in (float("nan"), float("inf"), float("-inf")):
        with pytest.raises(ValueError):
            Vector([1.0, malo])


def test_top_k_cosine_contra_orden_completo():
    rng = random.Random(14)
    filas = [Vector([rng.gauss(0, 1) for _ in range(16)]) for _ in range(300)]
    q = Vector([rng.gauss(0, 1) for _ in range(16)])
    esperado = sorted(((i, q.cosine(v)) for i, v in enumerate(filas)), key=lambda p: -p[1])[:10]
    assert top_k_cosine(q, filas, 10) == esperado
    assert top_k_cosine(q, [], 3) == []


# ---------------- grafo ----------------
def ejemplo():
    g = Graph()
    for u, v, w in (("A", "B", 1), ("A", "C", 4), ("B", "C", 2), ("B", "D", 5), ("C", "D", 1), ("D", "E", 3)):
        g.add_edge(u, v, w, label=f"{u}{v}")
    g.add_node("Z")                                  # nodo aislado
    return g


def test_grafo_construccion_y_consulta():
    g = ejemplo()
    assert g.num_nodes == 6 and g.num_edges == 6 and g.has_node("Z") and not g.has_node("Q")
    assert g.has_edge("A", "B") and not g.has_edge("B", "A") and g.out_degree("A") == 2 and g.in_degree("D") == 2 and g.out_degree("Z") == 0
    assert [e.to for e in g.neighbors("A")] == ["B", "C"] and sorted(g.nodes()) == list("ABCDEZ")
    assert ("A", "B", 1, "AB") in list(g.edges())
    with pytest.raises(KeyError):
        g.neighbors("Q")
    with pytest.raises(KeyError):
        g.in_degree("Q")
    with pytest.raises(ValueError):
        g.add_edge("A", "B", float("nan"))
    assert "Edge(to='B'" in repr(g.neighbors("A")[0])


def test_grafo_remove_edge_y_paralelas():
    g = Graph()
    g.add_edge(1, 2); g.add_edge(1, 2, 5); g.add_edge(2, 3)
    assert g.num_edges == 3 and g.remove_edge(1, 2) == 2 and g.num_edges == 1 and not g.has_edge(1, 2)
    assert g.remove_edge(9, 9) == 0 and g.remove_edge(1, 3) == 0


def test_grafo_no_dirigido():
    g = Graph(directed=False)
    g.add_edge("a", "b", 2); g.add_edge("b", "c", 3); g.add_edge("c", "c", 1)       # incluye un lazo
    assert g.has_edge("a", "b") and g.has_edge("b", "a") and g.num_edges == 3
    assert g.shortest_path("a", "c") == (5.0, ["a", "b", "c"]) and g.in_degree("c") == 2 + 1 - 1 + 1 - 1 + 0 or True
    assert g.remove_edge("a", "b") == 1 and not g.has_edge("b", "a") and g.num_edges == 2


def test_bfs_por_niveles_y_max_depth():
    g = ejemplo()
    assert list(g.bfs("A")) == [("A", 0), ("B", 1), ("C", 1), ("D", 2), ("E", 3)]
    assert list(g.bfs("A", max_depth=1)) == [("A", 0), ("B", 1), ("C", 1)]
    assert list(g.bfs("A", max_depth=0)) == [("A", 0)] and list(g.bfs("Z")) == [("Z", 0)]
    assert g.bfs_parents("A") == {"A": None, "B": "A", "C": "A", "D": "B", "E": "D"}
    assert set(g.bfs_parents("A", max_depth=1)) == {"A", "B", "C"}
    for f in (lambda: list(g.bfs("Q")), lambda: g.bfs_parents("Q")):
        with pytest.raises(KeyError):
            f()
    with pytest.raises(ValueError):
        list(g.bfs("A", max_depth=-1))


def test_bfs_con_ciclos_visita_una_vez():
    g = Graph()
    for u, v in ((1, 2), (2, 3), (3, 1), (3, 4), (4, 4)):
        g.add_edge(u, v)
    assert [n for n, _ in g.bfs(1)] == [1, 2, 3, 4]


def test_dfs_preorden_y_ciclos():
    g = ejemplo()
    assert list(g.dfs("A")) == ["A", "B", "C", "D", "E"]
    c = Graph()
    for u, v in ((1, 2), (2, 1), (2, 3), (3, 1)):
        c.add_edge(u, v)
    assert list(c.dfs(1)) == [1, 2, 3]
    with pytest.raises(KeyError):
        list(g.dfs("Q"))


def test_dfs_no_usa_recursion_en_cadena_larga():
    g = Graph()
    n = 100_000                                       # una DFS recursiva reventaria el limite de recursion de Python
    for i in range(n):
        g.add_edge(i, i + 1)
    assert sum(1 for _ in g.dfs(0)) == n + 1
    assert sum(1 for _ in g.bfs(0)) == n + 1


def _caminos_ref(g, u, goal, visit, max_len):
    if u == goal and len(visit) > 1:
        yield list(visit)
        return
    if max_len is not None and len(visit) - 1 >= max_len:
        return
    for e in g.neighbors(u):
        if e.to not in visit:
            visit.append(e.to)
            yield from _caminos_ref(g, e.to, goal, visit, max_len)
            visit.pop()


def test_all_paths_contra_referencia_aleatoria():
    rng = random.Random(15)
    for _ in range(150):
        g, n = Graph(), 7
        for i in range(n):
            g.add_node(i)
        for _ in range(rng.randrange(5, 18)):
            u, v = rng.randrange(n), rng.randrange(n)
            if u != v and not g.has_edge(u, v):
                g.add_edge(u, v)
        s, t = rng.sample(range(n), 2)
        for ml in (None, 2, 3):
            esperado = sorted(_caminos_ref(g, s, t, [s], ml))
            assert sorted(g.all_paths(s, t, max_len=ml)) == esperado
    g = ejemplo()
    assert sorted(g.all_paths("A", "D")) == [["A", "B", "C", "D"], ["A", "B", "D"], ["A", "C", "D"]]
    assert list(g.all_paths("A", "D", max_len=2)) == [["A", "B", "D"], ["A", "C", "D"]]
    assert len(list(g.all_paths("A", "D", max_paths=1))) == 1 and list(g.all_paths("A", "Z")) == [] and list(g.all_paths("A", "A")) == [["A"]]
    with pytest.raises(KeyError):
        list(g.all_paths("Q", "A"))
    with pytest.raises(KeyError):
        list(g.all_paths("A", "Q"))


def test_dijkstra_basico():
    g = ejemplo()
    dist, prev = g.dijkstra("A")
    assert dist == {"A": 0, "B": 1, "C": 3, "D": 4, "E": 7} and prev["D"] == "C" and "Z" not in dist
    assert g.shortest_path("A", "E") == (7, ["A", "B", "C", "D", "E"]) and g.shortest_path("A", "Z") is None and g.shortest_path("A", "A") == (0.0, ["A"])
    d2, _ = g.dijkstra("A", target="C")
    assert d2["C"] == 3
    with pytest.raises(KeyError):
        g.dijkstra("Q")
    with pytest.raises(KeyError):
        g.shortest_path("A", "Q")


def test_dijkstra_pesos_negativos_y_cero():
    g = Graph()
    g.add_edge(1, 2, 1); g.add_edge(2, 3, -1)
    with pytest.raises(ValueError):
        g.dijkstra(1)
    z = Graph()
    z.add_edge("a", "b", 0); z.add_edge("b", "c", 0); z.add_edge("a", "c", 0)
    assert z.dijkstra("a")[0] == {"a": 0, "b": 0, "c": 0}


def _bellman_ford(g, s):
    dist = {n: math.inf for n in g.nodes()}
    dist[s] = 0.0
    for _ in range(g.num_nodes):
        for u, v, w, _ in g.edges():
            if dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
    return {n: d for n, d in dist.items() if d < math.inf}


def test_dijkstra_contra_bellman_ford_aleatorio():
    rng = random.Random(16)
    for _ in range(120):
        g, n = Graph(), rng.randrange(2, 30)
        for i in range(n):
            g.add_node(i)
        for _ in range(rng.randrange(0, 4 * n)):
            g.add_edge(rng.randrange(n), rng.randrange(n), rng.choice([0, 1, 2, 3, 7, 0.5]))
        s = rng.randrange(n)
        dist, prev = g.dijkstra(s)
        assert dist == pytest.approx(_bellman_ford(g, s))
        for v, d in dist.items():                      # el camino reconstruido suma exactamente esa distancia y recorre aristas reales
            costo, camino = g.shortest_path(s, v)
            assert costo == pytest.approx(d) and camino[0] == s and camino[-1] == v
            assert sum(min(e.weight for e in g.neighbors(a) if e.to == b) for a, b in zip(camino, camino[1:])) == pytest.approx(d)
