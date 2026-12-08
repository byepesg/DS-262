import math
import random

import pytest

from aegis.ds import AVLTree, Trie, normalizar


# ---------------- AVL ----------------
def test_avl_insertar_buscar_duplicados():
    t = AVLTree()
    for cve, score in (("CVE-1", 9.8), ("CVE-2", 5.0), ("CVE-3", 9.8), ("CVE-4", 7.2)):
        t.insert(score, cve)
    assert t.search(9.8) == ["CVE-1", "CVE-3"] and t.search(5.0) == ["CVE-2"] and t.search(1.0) == []
    assert len(t) == 4 and 9.8 in t and 1.0 not in t and t.min_key() == 5.0 and t.max_key() == 9.8 and t.validate()


def test_avl_vacio():
    t = AVLTree()
    assert len(t) == 0 and t.height == 0 and list(t) == [] and list(t.range(1, 2)) == [] and t.delete(1) == 0 and not t.discard(1, "x")
    for f in (t.min_key, t.max_key):
        with pytest.raises(ValueError):
            f()


def test_avl_balanceo_con_claves_ordenadas():
    """Un arbol sin balancear degeneraria en lista (altura n); el AVL mantiene altura <= 1.44 log2(n+2)."""
    for orden in (range(1, 2049), range(2048, 0, -1)):
        t = AVLTree()
        for k in orden:
            t.insert(k, k)
        assert t.validate() and t.height <= 1.4405 * math.log2(len(t) + 2)
    assert t.height <= 16


@pytest.mark.parametrize("seed", [8, 9, 10])
def test_avl_contra_referencia_aleatoria(seed):
    rng = random.Random(seed)
    t, ref = AVLTree(), {}
    for paso in range(4000):
        k, v = rng.randrange(150), rng.randrange(1000)
        op = rng.random()
        if op < 0.55:
            t.insert(k, v); ref.setdefault(k, []).append(v)
        elif op < 0.75:
            quitados = t.delete(k)
            assert quitados == len(ref.pop(k, []))
        else:
            ok = t.discard(k, v)
            assert ok == (v in ref.get(k, []))
            if ok:
                ref[k].remove(v)
                if not ref[k]:
                    del ref[k]
        if paso % 50 == 0:
            assert t.validate()
        assert len(t) == sum(len(x) for x in ref.values())
    assert t.validate()
    assert [(k, v) for k, v in t] == [(k, v) for k in sorted(ref) for v in ref[k]]
    for k in range(150):
        assert t.search(k) == ref.get(k, [])


@pytest.mark.parametrize("seed", [11, 12])
def test_avl_rangos_contra_filtro_lineal(seed):
    rng = random.Random(seed)
    t, datos = AVLTree(), []
    for i in range(500):
        k = round(rng.uniform(0, 10), 1)
        t.insert(k, i); datos.append((k, i))
    for _ in range(300):
        lo, hi = sorted((round(rng.uniform(-1, 11), 1), round(rng.uniform(-1, 11), 1)))
        for inc_lo in (True, False):
            for inc_hi in (True, False):
                got = list(t.range(lo, hi, include_lo=inc_lo, include_hi=inc_hi))
                esperado = sorted(((k, v) for k, v in datos if (k > lo or (inc_lo and k == lo)) and (k < hi or (inc_hi and k == hi))), key=lambda p: p[0])
                assert [k for k, _ in got] == [k for k, _ in esperado] and sorted(got) == sorted(esperado)
    assert [k for k, _ in t.range(None, 3.0)] == sorted(k for k, _ in datos if k <= 3.0)
    assert [k for k, _ in t.range(9.0, None)] == sorted(k for k, _ in datos if k >= 9.0)
    assert len(list(t.range())) == 500 and list(t.range(5, 4)) == []


def test_avl_borrar_con_dos_hijos_y_raiz():
    t = AVLTree()
    for k in (50, 30, 70, 20, 40, 60, 80, 35, 45):
        t.insert(k, str(k))
    assert t.delete(30) == 1 and t.validate() and t.search(30) == []          # nodo con dos hijos
    assert t.delete(50) == 1 and t.validate()                                   # raiz
    assert [k for k, _ in t] == [20, 35, 40, 45, 60, 70, 80] and t.delete(999) == 0


# ---------------- Trie ----------------
def test_normalizar():
    assert normalizar("Ejecución") == "ejecucion" and normalizar("  ÑANDÚ ") == "  nandu " and normalizar("T1059.001") == "t1059.001"


def test_trie_basico_y_acentos():
    t = Trie()
    t.insert("Inyección de comandos", {"id": "T1059"})
    t.insert("Phishing", {"id": "T1566"})
    assert t.contains("inyeccion de comandos") and "PHISHING" in t and not t.contains("phish")
    assert t.get("phishing") == {"id": "T1566"} and t.get("nada", "NA") == "NA" and len(t) == 2
    assert t.starts_with("inyec") and t.starts_with("") and not t.starts_with("zzz")
    assert t.autocomplete("inyec") == [("Inyección de comandos", {"id": "T1059"})]


def test_trie_autocompletar_orden_limite_y_actualizar():
    t = Trie()
    for w in ("Process Injection", "Process Discovery", "Proxy", "Phishing", "process injection"):
        t.insert(w)
    assert len(t) == 4                                                          # la repetida (misma clave normalizada) no suma
    assert [w for w, _ in t.autocomplete("pro")] == ["Process Discovery", "process injection", "Proxy"]    # alfabetico; la repetida reemplazo el texto original
    assert [w for w, _ in t.autocomplete("pro", limit=2)] == ["Process Discovery", "process injection"]
    assert t.autocomplete("pro", limit=0) == [] and t.autocomplete("zzz") == []
    with pytest.raises(ValueError):
        t.autocomplete("p", limit=-1)
    with pytest.raises(ValueError):
        t.insert("   ")


def test_trie_borrar_y_podar():
    t = Trie()
    for w in ("car", "card", "care", "cat"):
        t.insert(w)
    assert t.delete("card") and not t.contains("card") and t.contains("car") and len(t) == 3
    assert not t.delete("card") and not t.delete("zzz") and not t.delete("ca")     # 'ca' es prefijo, no palabra
    assert t.delete("care") and t.delete("car") and t.delete("cat")
    assert len(t) == 0 and not t.starts_with("c") and t._root.children == {}        # poda total: no quedan nodos huerfanos
    assert list(t.words()) == []


def test_trie_contra_filtro_lineal_aleatorio():
    rng = random.Random(13)
    palabras = {"".join(rng.choice("abcdeé") for _ in range(rng.randrange(1, 7))) for _ in range(800)}
    t = Trie()
    for w in palabras:
        t.insert(w)
    por_norm = {normalizar(w): w for w in palabras}
    assert len(t) == len(por_norm) and list(t.words()) == [por_norm[n] for n in sorted(por_norm)]
    for _ in range(300):
        pref = "".join(rng.choice("abcde") for _ in range(rng.randrange(0, 4)))
        esperado = [por_norm[n] for n in sorted(por_norm) if n.startswith(pref)]
        assert [w for w, _ in t.autocomplete(pref, limit=10**6)] == esperado
        assert [w for w, _ in t.autocomplete(pref, limit=5)] == esperado[:5]


def test_avl_discard_ultimo_valor_elimina_el_nodo():
    t = AVLTree()
    t.insert(5, "a"); t.insert(3, "b"); t.insert(8, "c")
    assert t.discard(3, "b") and t.search(3) == [] and len(t) == 2 and t.validate() and 3 not in t
    assert not t.discard(3, "b")                                                # ya no esta
    assert not t.discard(5, "zzz") and len(t) == 2                              # valor ausente: no cambia nada


def test_avl_validate_detecta_corrupcion():
    """El verificador de invariantes debe FALLAR cuando el arbol esta roto (si dijera siempre True, las demas pruebas no valdrian nada)."""
    from aegis.ds.avl import _Node

    def arbol():
        t = AVLTree()
        for k in (4, 2, 6, 1, 3, 5, 7):
            t.insert(k, k)
        assert t.validate()
        return t

    t = arbol(); t._root.left.key = 100                                         # orden BST roto
    assert not t.validate()
    t = arbol(); t._root.left.values = []                                       # nodo sin valores
    assert not t.validate()
    t = arbol(); t._root.left.left.left = _Node(0, 0)                           # hijo agregado sin actualizar la altura
    assert not t.validate()
    t = arbol(); n1, n2 = _Node(0, 0), _Node(-1, -1); n1.left, n1.height = n2, 2; t._root.left.left.left = n1    # cadena de 2 niveles: desbalance
    assert not t.validate()
    t = arbol(); t._n += 1                                                      # conteo de valores desincronizado
    assert not t.validate()
