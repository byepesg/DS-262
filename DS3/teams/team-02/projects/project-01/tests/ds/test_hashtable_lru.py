import random
from collections import OrderedDict

import pytest

from aegis.ds import HashTable, LRUCache


# ---------------- tabla hash ----------------
def test_hashtable_basico():
    t = HashTable()
    t["T1566"] = "Phishing"
    t.put("CVE-2024-3400", 10.0)
    assert t["T1566"] == "Phishing" and t.get("nada") is None and t.get("nada", 7) == 7
    assert "T1566" in t and "otra" not in t and len(t) == 2
    t["T1566"] = "otra"                              # actualizar no duplica
    assert len(t) == 2 and t["T1566"] == "otra"
    assert t.remove("T1566") == "otra" and len(t) == 1
    with pytest.raises(KeyError):
        t["T1566"]
    with pytest.raises(KeyError):
        del t["T1566"]


def test_hashtable_valor_none_y_claves_raras():
    t = HashTable()
    t["k"] = None
    assert "k" in t and t["k"] is None               # None es un valor valido, no "ausente"
    t[None] = 1; t[(1, 2)] = 2; t[3.5] = 3; t[True] = 4
    assert t[None] == 1 and t[(1, 2)] == 2 and t[3.5] == 3 and t[1] == 4      # True == 1
    assert [] not in t                                # clave no hasheable: simplemente no esta


def test_hashtable_redimensiona_y_conserva():
    t = HashTable(2)
    for i in range(1000):
        t[f"k{i}"] = i
    assert len(t) == 1000 and t.capacity >= 1000 / HashTable.MAX_LOAD and t.load_factor <= HashTable.MAX_LOAD
    assert all(t[f"k{i}"] == i for i in range(1000))
    assert sorted(t) == sorted(f"k{i}" for i in range(1000)) and sorted(t.values()) == list(range(1000))
    assert dict(t.items()) == {f"k{i}": i for i in range(1000)}
    t.clear()
    assert len(t) == 0 and "k1" not in t


def test_hashtable_colisiones_forzadas():
    class Malo:                                       # TODAS las claves colisionan: el peor caso (cadena larga) debe seguir siendo correcto
        def __init__(self, n): self.n = n
        def __hash__(self): return 42
        def __eq__(self, o): return isinstance(o, Malo) and o.n == self.n
    t = HashTable()
    for i in range(200):
        t[Malo(i)] = i
    assert len(t) == 200 and t.longest_chain() == 200
    assert all(t[Malo(i)] == i for i in range(200))
    for i in range(0, 200, 2):
        del t[Malo(i)]
    assert len(t) == 100 and Malo(1) in t and Malo(2) not in t


def test_hashtable_capacidad_invalida():
    with pytest.raises(ValueError):
        HashTable(0)
    assert HashTable(5).capacity == 8                # se redondea a potencia de 2


def test_hashtable_contra_dict_aleatorio():
    rng = random.Random(6)
    t, ref = HashTable(), {}
    for _ in range(8000):
        k = rng.randrange(300)
        op = rng.random()
        if op < 0.5:
            v = rng.randrange(10**6); t[k] = v; ref[k] = v
        elif op < 0.8:
            assert t.get(k, "NA") == ref.get(k, "NA")
        elif k in ref:
            assert t.remove(k) == ref.pop(k)
        else:
            with pytest.raises(KeyError):
                t.remove(k)
        assert len(t) == len(ref)
    assert dict(t.items()) == ref


# ---------------- LRU ----------------
def test_lru_expulsa_el_menos_usado():
    c = LRUCache(2)
    c.put("a", 1); c.put("b", 2)
    assert c.get("a") == 1                           # a pasa a ser el mas reciente
    c.put("c", 3)                                    # expulsa b
    assert c.get("b") is None and c.get("a") == 1 and c.get("c") == 3
    assert c.keys_by_recency() == ["c", "a"] and c.evictions == 1 and len(c) == 2


def test_lru_actualizar_peek_delete_y_stats():
    c = LRUCache(2)
    c.put("a", 1); c.put("b", 2); c.put("a", 10)    # actualizar mueve al frente y no expulsa
    assert c.keys_by_recency() == ["a", "b"] and len(c) == 2 and c.peek("b") == 2
    assert c.keys_by_recency() == ["a", "b"]         # peek no altera el orden
    assert c.delete("a") and not c.delete("a") and "a" not in c and "b" in c
    c.get("b"); c.get("zzz")
    s = c.stats()
    assert s["hits"] == 1 and s["misses"] == 1 and s["tasa_acierto"] == 0.5
    c.clear()
    assert len(c) == 0 and c.get("b") is None


def test_lru_valor_none_y_capacidad_uno():
    c = LRUCache(1)
    c.put("k", None)
    assert "k" in c and c.get("k", "NA") is None and c.hits == 1
    c.put("j", 1)
    assert "k" not in c and len(c) == 1


def test_lru_ttl_con_reloj_inyectado():
    ahora = [100.0]
    c = LRUCache(3, ttl=10, clock=lambda: ahora[0])
    c.put("a", 1)
    ahora[0] = 109.9
    assert c.get("a") == 1 and "a" in c
    ahora[0] = 110.0                                 # justo en el limite: ya expiro
    assert c.get("a") is None and c.expirations == 1 and len(c) == 0
    c.put("b", 2); ahora[0] = 115
    c.put("b", 3)                                    # actualizar renueva el TTL
    ahora[0] = 124
    assert c.peek("b") == 3
    ahora[0] = 126
    assert c.peek("b") is None and "b" not in c


def test_lru_on_evict_y_validaciones():
    evict = []
    c = LRUCache(2, on_evict=lambda k, v: evict.append((k, v)))
    c.put(1, "x"); c.put(2, "y"); c.put(3, "z")
    assert evict == [(1, "x")]
    with pytest.raises(ValueError):
        LRUCache(0)
    with pytest.raises(ValueError):
        LRUCache(1, ttl=0)


def test_lru_contra_ordereddict_aleatorio():
    rng = random.Random(7)
    cap = 25
    c, ref = LRUCache(cap), OrderedDict()
    for _ in range(20000):
        k = rng.randrange(60)
        if rng.random() < 0.55:
            v = rng.randrange(1000); c.put(k, v)
            ref[k] = v; ref.move_to_end(k, last=False)
            if len(ref) > cap:
                ref.popitem(last=True)
        else:
            esperado = ref.get(k, "NA")
            assert c.get(k, "NA") == esperado
            if k in ref:
                ref.move_to_end(k, last=False)
        assert len(c) == len(ref)
    assert c.keys_by_recency() == list(ref)


def test_lru_thread_safe_con_hilos():
    import threading
    c = LRUCache(50, thread_safe=True)
    def trabajo(seed):
        rng = random.Random(seed)
        for _ in range(3000):
            k = rng.randrange(100)
            c.put(k, k) if rng.random() < 0.5 else c.get(k)
    hilos = [threading.Thread(target=trabajo, args=(s,)) for s in range(8)]
    [h.start() for h in hilos]; [h.join() for h in hilos]
    assert len(c) <= 50 and all(c.peek(k) == k for k in c.keys_by_recency())
