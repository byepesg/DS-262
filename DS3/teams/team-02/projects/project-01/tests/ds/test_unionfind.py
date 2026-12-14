import random
import pytest
from aegis.ds import UnionFind

def referencia(n, pares):                                  # componentes por busqueda en anchura con diccionarios (referencia independiente)
    ady = {i: set() for i in range(n)}
    for a, b in pares: ady[a].add(b); ady[b].add(a)
    visto, comps = set(), []
    for i in range(n):
        if i in visto: continue
        comp, cola = [], [i]; visto.add(i)
        while cola:
            u = cola.pop(); comp.append(u)
            for v in ady[u]:
                if v not in visto: visto.add(v); cola.append(v)
        comps.append(frozenset(comp))
    return set(comps)

@pytest.mark.parametrize("semilla", range(8))
def test_igual_que_la_referencia(semilla):
    r = random.Random(semilla); n = r.randrange(5, 80); pares = [(r.randrange(n), r.randrange(n)) for _ in range(r.randrange(0, 90))]
    uf = UnionFind(range(n))
    for a, b in pares: uf.union(a, b)
    assert {frozenset(c) for c in uf.conjuntos()} == referencia(n, pares) and uf.n_conjuntos == len(referencia(n, pares))

def test_basico_y_retornos():
    uf = UnionFind("abc")
    assert uf.n_conjuntos == 3 and len(uf) == 3 and "a" in uf and "z" not in uf
    assert uf.union("a", "b") is True and uf.union("b", "a") is False and uf.conectados("a", "b") and not uf.conectados("a", "c")
    assert uf.tamano("a") == 2 and uf.n_conjuntos == 2
    uf.union("c", "d"); assert "d" in uf and len(uf) == 4                     # union crea elementos ausentes
    with pytest.raises(KeyError): uf.find("zzz")
    uf.agregar("a"); assert len(uf) == 4                                      # agregar es idempotente

def test_cadena_larga_sin_recursion_y_compresion():
    n = 100_000; uf = UnionFind(range(n))
    for i in range(n - 1): uf.union(i, i + 1)
    assert uf.n_conjuntos == 1 and uf.tamano(0) == n and uf.find(0) == uf.find(n - 1)

def test_conjuntos_conservan_orden_de_insercion():
    uf = UnionFind([3, 1, 2, 9]); uf.union(9, 3); assert [sorted(c) for c in uf.conjuntos()] != [] and uf.conjuntos()[0][0] == 3
