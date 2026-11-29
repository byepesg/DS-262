import pytest

from aegis_ds.graph import Graph


def grafo_simple():
    # A -> B -> D
    #  \-> C -/
    g = Graph()
    g.agregar_arista("A", "B")
    g.agregar_arista("A", "C")
    g.agregar_arista("B", "D")
    g.agregar_arista("C", "D")
    return g


def test_agregar_arista_crea_nodos_implicitos():
    g = Graph()
    g.agregar_arista("x", "y", peso=2.0)
    assert len(g) == 2
    assert list(g.vecinos("x")) == [("y", 2.0)]


def test_nodo_desconocido_lanza_error():
    g = grafo_simple()
    with pytest.raises(KeyError):
        g.vecinos("Z")
    with pytest.raises(KeyError):
        g.bfs("Z")


def test_bfs_visita_por_niveles():
    g = grafo_simple()
    orden = g.bfs("A")
    assert len(orden) == 4  # cada nodo visitado exactamente una vez
    assert orden[0] == "A"
    assert set(orden[1:3]) == {"B", "C"}
    assert orden[3] == "D"


def test_bfs_no_repite_nodos_con_ciclos():
    g = Graph()
    g.agregar_arista("A", "B")
    g.agregar_arista("B", "A")  # ciclo
    g.agregar_arista("B", "C")
    orden = g.bfs("A")
    assert orden == ["A", "B", "C"]


def test_dfs_visita_todos_los_alcanzables():
    g = grafo_simple()
    orden = g.dfs("A")
    assert orden[0] == "A"
    assert set(orden) == {"A", "B", "C", "D"}
    assert len(orden) == 4


def test_dfs_no_repite_con_ciclos():
    g = Graph()
    g.agregar_arista("A", "B")
    g.agregar_arista("B", "A")
    orden = g.dfs("A")
    assert orden == ["A", "B"]


def test_dijkstra_elige_el_camino_mas_barato():
    g = Graph()
    g.agregar_arista("A", "B", peso=1)
    g.agregar_arista("A", "C", peso=5)
    g.agregar_arista("B", "C", peso=1)
    g.agregar_arista("C", "D", peso=1)
    distancias, _ = g.dijkstra("A")
    assert distancias["A"] == 0
    assert distancias["B"] == 1
    assert distancias["C"] == 2  # A->B->C (1+1), no A->C (5)
    assert distancias["D"] == 3


def test_dijkstra_nodo_inalcanzable_no_aparece():
    g = Graph()
    g.agregar_arista("A", "B")
    g.agregar_nodo("Z")  # sin aristas hacia el
    distancias, _ = g.dijkstra("A")
    assert "Z" not in distancias


def test_dijkstra_rechaza_pesos_negativos():
    g = Graph()
    g.agregar_arista("A", "B", peso=-1)
    with pytest.raises(ValueError):
        g.dijkstra("A")


def test_camino_mas_corto_reconstruye_la_ruta():
    g = Graph()
    g.agregar_arista("A", "B", peso=1)
    g.agregar_arista("A", "C", peso=5)
    g.agregar_arista("B", "C", peso=1)
    camino, costo = g.camino_mas_corto("A", "C")
    assert camino == ["A", "B", "C"]
    assert costo == 2


def test_camino_mas_corto_sin_alcanzar_destino():
    g = Graph()
    g.agregar_arista("A", "B")
    g.agregar_nodo("Z")
    camino, costo = g.camino_mas_corto("A", "Z")
    assert camino is None
    assert costo == float("inf")


def test_escenario_attck_tecnica_tactica_grupo_mitigacion():
    """Replica el patron real de AEGIS: Group-USES->Technique-BELONGS_TO->
    Tactic, Technique-MITIGATED_BY->Mitigation (ver aegis/docs/CONTRATO_IDS.md
    del repositorio de Bases de Datos del mismo proyecto)."""
    g = Graph()
    g.agregar_arista("G0016", "T1021.002", peso=1)  # USES
    g.agregar_arista("T1021.002", "TA0008", peso=1)  # BELONGS_TO
    g.agregar_arista("T1021.002", "M1026", peso=1)  # MITIGATED_BY

    alcanzables = g.bfs("G0016")
    assert set(alcanzables) == {"G0016", "T1021.002", "TA0008", "M1026"}

    camino, costo = g.camino_mas_corto("G0016", "M1026")
    assert camino == ["G0016", "T1021.002", "M1026"]
    assert costo == 2
