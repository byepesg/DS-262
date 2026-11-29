#!/usr/bin/env python3
"""Benchmarks de aegis.ds contra la alternativa INGENUA (y contra la biblioteca estandar de C como referencia). Genera docs/BENCHMARKS_DS.md y benchmarks/resultados.json.
Uso: .venv/bin/python -I benchmarks/bench_ds.py [rapido]
Metodo: time.perf_counter, mejor de 3 repeticiones, semilla fija. La pendiente empirica es log(t_final/t_inicial)/log(n_final/n_inicial): ~1 lineal, ~2 cuadratica, ~0 constante."""
import array, collections, heapq, json, math, random, sys, time, tracemalloc
from pathlib import Path
R = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(R))
from aegis.ds import AVLTree, Graph, HashTable, LRUCache, Queue, Trie, Vector, normalizar, top_k, top_k_cosine

RAPIDO = "rapido" in sys.argv
rng = random.Random(2026)
def medir(f, rep=3):
    mejor = math.inf
    for _ in range(rep):
        t = time.perf_counter(); f(); mejor = min(mejor, time.perf_counter() - t)
    return mejor
def pend(ns, ts):
    return math.log(ts[-1] / ts[0]) / math.log(ns[-1] / ns[0]) if ts[0] > 0 and ts[-1] > 0 and ns[-1] > ns[0] else float("nan")
def ms(x): return "n/d" if x is None else (f"{x*1000:.2f}" if x < 1 else f"{x:.2f} s".replace(".", ".")) if False else ("n/d" if x is None else f"{x*1000:,.1f}")
RES, MD = {}, []
def tabla(titulo, nota, cols, filas, pendientes):
    MD.append(f"\n### {titulo}\n\n{nota}\n\n| " + " | ".join(cols) + " |\n|" + "---|" * len(cols))
    for f in filas: MD.append("| " + " | ".join(str(x) for x in f) + " |")
    MD.append("\n**Pendiente empirica (log-log):** " + "; ".join(f"{k} = {v:.2f}" for k, v in pendientes.items()))
    print(titulo, {k: round(v, 2) for k, v in pendientes.items()}, flush=True)

# ------------------------------------------------------------------ 1. top-k
def merge_sort(a):
    if len(a) <= 1: return a
    m = len(a) // 2; i = j = 0; L, Rr = merge_sort(a[:m]), merge_sort(a[m:]); out = []
    while i < len(L) and j < len(Rr):
        if L[i] >= Rr[j]: out.append(L[i]); i += 1
        else: out.append(Rr[j]); j += 1
    return out + L[i:] + Rr[j:]
ns = [10_000, 40_000, 160_000] if RAPIDO else [10_000, 40_000, 160_000, 640_000]; K = 10; f_h, f_ms, f_s, f_n = [], [], [], []
for n in ns:
    d = [rng.random() for _ in range(n)]
    f_h.append(medir(lambda: top_k(d, K))); f_ms.append(medir(lambda: merge_sort(d)[:K], 1)); f_s.append(medir(lambda: sorted(d, reverse=True)[:K])); f_n.append(medir(lambda: heapq.nlargest(K, d)))
tabla("1. Top-k (k=10): heap propio vs ordenar todo", "Fusion de resultados: quedarse con los 10 mejores de n. 'Ordenar todo (Python)' es la alternativa ingenua en el mismo lenguaje; `sorted` y `heapq.nlargest` son implementaciones en C (referencia, no comparables en constante).",
      ["n", "top_k propio (ms)", "ordenar todo, Python (ms)", "sorted() C (ms)", "heapq.nlargest C (ms)"], [[f"{n:,}", ms(a), ms(b), ms(c), ms(d_)] for n, a, b, c, d_ in zip(ns, f_h, f_ms, f_s, f_n)],
      {"top_k propio": pend(ns, f_h), "ordenar todo Python": pend(ns, f_ms), "sorted C": pend(ns, f_s)})
RES["top_k"] = {"n": ns, "propio": f_h, "orden_python": f_ms, "sorted_c": f_s, "nlargest_c": f_n}

# ------------------------------------------------------------------ 2. LRU
def zipf_keys(n, universo):
    return [min(universo - 1, int(rng.paretovariate(1.1)) - 1 + rng.randrange(0, 2)) % universo for _ in range(n)]
class LRUIngenuo:                                            # lista ordenada por uso: buscar y mover cuesta O(capacidad)
    def __init__(self, cap): self.cap, self.a = cap, []
    def get(self, k):
        for i, (kk, v) in enumerate(self.a):
            if kk == k: self.a.insert(0, self.a.pop(i)); return v
        return None
    def put(self, k, v):
        for i, (kk, _) in enumerate(self.a):
            if kk == k: self.a.pop(i); break
        self.a.insert(0, (k, v))
        if len(self.a) > self.cap: self.a.pop()
caps = [100, 400, 1600] if RAPIDO else [100, 400, 1600, 6400]; OPS = 10_000
def correr_lru(ks, cap):
    def carga(c):
        for k in ks:
            if c.get(k) is None: c.put(k, k)
    class OD:
        def __init__(s): s.d = collections.OrderedDict()
        def get(s, k):
            if k in s.d: s.d.move_to_end(k); return s.d[k]
        def put(s, k, v):
            s.d[k] = v; s.d.move_to_end(k)
            if len(s.d) > cap: s.d.popitem(last=False)
    return medir(lambda: carga(LRUCache(cap))), medir(lambda: carga(LRUIngenuo(cap)), 1), medir(lambda: carga(OD()))
l_p, l_i, l_o, s_p, s_i, s_o = [], [], [], [], [], []
for cap in caps:
    a_, b_, c_ = correr_lru([rng.randrange(cap * 2) for _ in range(OPS)], cap); l_p.append(a_); l_i.append(b_); l_o.append(c_)           # carga UNIFORME: el ingenuo busca en toda la lista
    a_, b_, c_ = correr_lru(zipf_keys(OPS, cap * 4), cap); s_p.append(a_); s_i.append(b_); s_o.append(c_)                                  # carga SESGADA: las claves calientes siempre estan al frente
tabla("2a. Cache LRU, carga UNIFORME: lista doble + tabla hash vs lista ordenada", f"{OPS:,} consultas (get; si falla, put) con claves uniformes sobre el doble de la capacidad (~50 % de aciertos): el ingenuo recorre la lista en cada operacion. `OrderedDict` (C) es la referencia.",
      ["capacidad", "LRU propio (ms)", "LRU ingenuo, lista (ms)", "OrderedDict C (ms)"], [[f"{c:,}", ms(a), ms(b), ms(o)] for c, a, b, o in zip(caps, l_p, l_i, l_o)],
      {"LRU propio": pend(caps, l_p), "LRU ingenuo": pend(caps, l_i)})
tabla("2b. Cache LRU, carga SESGADA (mucha repeticion)", "Mismo experimento con claves de distribucion muy sesgada. **Aqui el ingenuo GANA** mientras la capacidad es pequena: las claves calientes viven al frente de la lista y se encuentran de inmediato; el LRU propio paga el costo fijo de la tabla hash y la lista doble. El O(1) del LRU propio solo compensa cuando la carga NO es tan favorable o la capacidad crece.",
      ["capacidad", "LRU propio (ms)", "LRU ingenuo, lista (ms)", "OrderedDict C (ms)"], [[f"{c:,}", ms(a), ms(b), ms(o)] for c, a, b, o in zip(caps, s_p, s_i, s_o)],
      {"LRU propio": pend(caps, s_p), "LRU ingenuo": pend(caps, s_i)})
RES["lru"] = {"capacidades": caps, "uniforme": {"propio": l_p, "ingenuo": l_i, "ordereddict_c": l_o}, "sesgada": {"propio": s_p, "ingenuo": s_i, "ordereddict_c": s_o}}

# ------------------------------------------------------------------ 3. cola
ns = [5_000, 10_000, 20_000, 40_000, 80_000]; q_p, q_i, q_d = [], [], []
def cola_propia(n):
    q = Queue()
    for i in range(n): q.enqueue(i)
    while q: q.dequeue()
def cola_lista(n):
    a = list(range(n))
    while a: a.pop(0)
def cola_deque(n):
    d = collections.deque(range(n))
    while d: d.popleft()
for n in ns:
    q_p.append(medir(lambda: cola_propia(n))); q_i.append(medir(lambda: cola_lista(n), 1)); q_d.append(medir(lambda: cola_deque(n)))
tabla("3. Cola FIFO: lista enlazada vs list.pop(0)", "Encolar n elementos y desencolarlos todos. `list.pop(0)` desplaza todo el arreglo en cada extraccion; `deque` (C) es la referencia.",
      ["n", "Queue propia (ms)", "list.pop(0) (ms)", "deque C (ms)"], [[f"{n:,}", ms(a), ms(b), ms(c)] for n, a, b, c in zip(ns, q_p, q_i, q_d)], {"Queue propia": pend(ns, q_p), "list.pop(0)": pend(ns, q_i)})
RES["cola"] = {"n": ns, "propia": q_p, "pop0": q_i, "deque_c": q_d}

# ------------------------------------------------------------------ 4. AVL por rango
ns = [10_000, 40_000, 160_000]; a_q, a_l, a_b = [], [], []
for n in ns:
    datos = [(round(rng.uniform(0, 10), 4), i) for i in range(n)]; t = AVLTree()
    for k, v in datos: t.insert(k, v)
    ancho = 50 / n * 10; qs = [rng.uniform(0, 10 - ancho) for _ in range(200)]                  # ~50 resultados por consulta
    a_b.append(medir(lambda: [AVLTree().insert(k, v) for k, v in datos[:2000]]) * n / 2000)       # costo de construir (extrapolado de 2.000 insertados)
    a_q.append(medir(lambda: [list(t.range(lo, lo + ancho)) for lo in qs]) / 200)
    a_l.append(medir(lambda: [[(k, v) for k, v in datos if lo <= k <= lo + ancho] for lo in qs[:10]]) / 10)
tabla("4. AVL: consulta por rango vs recorrido lineal", "CVEs indexados por puntaje; cada consulta devuelve ~50 resultados (como 'entre 9.0 y 10'). Tiempo POR CONSULTA.",
      ["n", "AVL.range (us)", "filtro lineal (us)", "aceleracion"], [[f"{n:,}", f"{a*1e6:.1f}", f"{b*1e6:,.0f}", f"{b/a:,.0f}x"] for n, a, b in zip(ns, a_q, a_l)], {"AVL.range": pend(ns, a_q), "filtro lineal": pend(ns, a_l)})
RES["avl"] = {"n": ns, "rango": a_q, "lineal": a_l}

# ------------------------------------------------------------------ 5. trie con nombres reales
import json as _j
stix = _j.loads((R / "data/raw/enterprise-attack-20.1.json").read_text())["objects"]
reales = sorted({o["name"] for o in stix if o.get("type") in ("attack-pattern", "intrusion-set", "malware", "tool") and not o.get("revoked") and not o.get("x_mitre_deprecated")})
def escalar(n):
    out = list(reales)
    while len(out) < n: out.append(rng.choice(reales) + " " + "".join(rng.choice("abcdefghij") for _ in range(4)))
    return out[:n] if n < len(out) else out
ns = [len(reales), 20_000, 80_000]; t_t, t_l = [], []
for n in ns:
    nombres = escalar(n); tr = Trie()
    for w in nombres: tr.insert(w)
    norm = [(normalizar(w), w) for w in nombres]; prefs = [normalizar(rng.choice(reales))[:rng.randrange(3, 6)] for _ in range(200)]
    t_t.append(medir(lambda: [tr.autocomplete(p, 10) for p in prefs]) / 200)
    t_l.append(medir(lambda: [sorted(w for nw, w in norm if nw.startswith(p))[:10] for p in prefs[:20]]) / 20)
tabla("5. Trie: autocompletar vs recorrer todos los nombres", f"Nombres reales de ATT&CK 20.1 ({len(reales):,}: tecnicas, grupos, software) ampliados con variantes sinteticas. Prefijo de 3 a 5 letras; 10 sugerencias; tiempo POR CONSULTA.",
      ["n nombres", "Trie (us)", "recorrido lineal (us)", "aceleracion"], [[f"{n:,}", f"{a*1e6:.1f}", f"{b*1e6:,.0f}", f"{b/a:,.0f}x"] for n, a, b in zip(ns, t_t, t_l)], {"Trie": pend(ns, t_t), "lineal": pend(ns, t_l)})
RES["trie"] = {"n": ns, "trie": t_t, "lineal": t_l}

# ------------------------------------------------------------------ 6. tabla hash
ns = [2_000, 8_000, 32_000]; h_p, h_d, h_l = [], [], []
for n in ns:
    claves = [f"T{i:05d}" for i in range(n)]; ht = HashTable(); d = {}
    for i, k in enumerate(claves): ht[k] = i; d[k] = i
    lista = [(k, i) for i, k in enumerate(claves)]; qs = [rng.choice(claves) for _ in range(2000)]
    def en_lista(k):
        for kk, v in lista:
            if kk == k: return v
    h_p.append(medir(lambda: [ht.get(k) for k in qs]) / 2000); h_d.append(medir(lambda: [d.get(k) for k in qs]) / 2000); h_l.append(medir(lambda: [en_lista(k) for k in qs[:100]]) / 100)
tabla("6. Tabla hash: busqueda por ID", "Buscar entidades por ID (T#####). Tiempo POR BUSQUEDA. `dict` (C) es la referencia; la lista de pares es la alternativa ingenua.",
      ["n entidades", "HashTable propia (us)", "dict C (us)", "lista de pares (us)"], [[f"{n:,}", f"{a*1e6:.2f}", f"{b*1e6:.2f}", f"{c*1e6:,.1f}"] for n, a, b, c in zip(ns, h_p, h_d, h_l)], {"HashTable": pend(ns, h_p), "lista de pares": pend(ns, h_l)})
RES["hash"] = {"n": ns, "propia": h_p, "dict_c": h_d, "lista": h_l}

# ------------------------------------------------------------------ 7. grafo / Dijkstra
def dijkstra_ingenuo(adj, s):                                    # O(V^2): busca el minimo recorriendo todo en cada paso
    dist = {u: math.inf for u in adj}; dist[s] = 0.0; hecho = set()
    for _ in range(len(adj)):
        u = min((x for x in adj if x not in hecho), key=lambda x: dist[x], default=None)
        if u is None or dist[u] == math.inf: break
        hecho.add(u)
        for v, w in adj[u]:
            if dist[u] + w < dist[v]: dist[v] = dist[u] + w
    return dist
ns = [1000, 2000, 4000]; g_h, g_i = [], []
for n in ns:
    g = Graph(); adj = {i: [] for i in range(n)}
    for i in range(n): g.add_node(i)
    for _ in range(5 * n):
        u, v, w = rng.randrange(n), rng.randrange(n), rng.uniform(0.1, 5)
        g.add_edge(u, v, w); adj[u].append((v, w))
    g_h.append(medir(lambda: g.dijkstra(0))); g_i.append(medir(lambda: dijkstra_ingenuo(adj, 0), 1))
    ref = dijkstra_ingenuo(adj, 0); mio = g.dijkstra(0)[0]
    assert all(abs(mio[k] - ref[k]) < 1e-9 for k in mio), "Dijkstra propio difiere del ingenuo"
tabla("7a. Dijkstra con heap vs version O(V^2)", "Grafos aleatorios dispersos (E = 5V). Ambas dan las MISMAS distancias (comprobado en cada tamano).", ["V", "Dijkstra con heap (ms)", "Dijkstra O(V^2) (ms)", "aceleracion"],
      [[f"{n:,}", ms(a), ms(b), f"{b/a:.1f}x"] for n, a, b in zip(ns, g_h, g_i)], {"con heap": pend(ns, g_h), "O(V^2)": pend(ns, g_i)})
RES["dijkstra"] = {"V": ns, "heap": g_h, "cuadratico": g_i}
# --- grafo REAL de ATT&CK
por = {o["id"]: o for o in stix}; ext = lambda o: next((r["external_id"] for r in o.get("external_references", []) if r.get("source_name") == "mitre-attack"), None)
vivo = lambda o: o and not o.get("revoked") and not o.get("x_mitre_deprecated")
G = Graph(directed=False)
for r in stix:
    if r.get("type") != "relationship" or r.get("revoked"): continue
    s, d = por.get(r["source_ref"]), por.get(r["target_ref"])
    if not s or not d or not vivo(s) or not vivo(d): continue
    if r["relationship_type"] == "uses" and s["type"] in ("intrusion-set", "malware", "tool") and d["type"] == "attack-pattern": G.add_edge(ext(s), ext(d), 1.0, "USES")
    elif r["relationship_type"] == "mitigates" and s["type"] == "course-of-action" and d["type"] == "attack-pattern": G.add_edge(ext(d), ext(s), 0.5, "MITIGATED_BY")
    elif r["relationship_type"] == "subtechnique-of": G.add_edge(ext(s), ext(d), 0.2, "SUBTECHNIQUE_OF")
t0 = "T1059.001"; tm = medir(lambda: list(G.bfs(t0, max_depth=2))); niv = collections.Counter(d for _, d in G.bfs(t0, max_depth=3))
dj = medir(lambda: G.dijkstra(t0)); camino = G.shortest_path(t0, "M1026"); caminos = list(G.all_paths(t0, "M1026", max_len=3, max_paths=5))
MD.append(f"\n### 7b. Grafo REAL de ATT&CK 20.1 ({G.num_nodes:,} nodos, {G.num_edges:,} aristas, no dirigido)\n\n| operacion | resultado | tiempo |\n|---|---|---|\n| BFS desde {t0} a 2 saltos | {sum(1 for _ in G.bfs(t0, max_depth=2)):,} nodos | {tm*1000:.1f} ms |\n| BFS a 3 saltos (nodos por nivel) | {dict(sorted(niv.items()))} | - |\n| Dijkstra completo desde {t0} | {len(G.dijkstra(t0)[0]):,} nodos alcanzados | {dj*1000:.1f} ms |\n| Ruta de menor costo {t0} -> M1026 (mitigacion) | costo {camino[0]:.2f}, {len(camino[1])} nodos: {' -> '.join(camino[1])} | - |\n| Caminos simples {t0} -> M1026 (max 3 aristas, hasta 5) | {len(caminos)} encontrados | - |")
print("grafo real:", G.num_nodes, G.num_edges, "BFS2", round(tm * 1000, 1), "ms", camino, flush=True)
RES["grafo_real"] = {"nodos": G.num_nodes, "aristas": G.num_edges, "bfs2_s": tm, "dijkstra_s": dj}

# ------------------------------------------------------------------ 8. vectores
D, N = 2560, 706
filas_l = [[rng.gauss(0, 1) for _ in range(D)] for _ in range(N)]; q_l = [rng.gauss(0, 1) for _ in range(D)]
tracemalloc.start(); filas_v = [Vector(r) for r in filas_l]; mem_v = tracemalloc.get_traced_memory()[0]; tracemalloc.stop()
tracemalloc.start(); copia = [[x + 0.0 for x in r] for r in filas_l]; mem_l = tracemalloc.get_traced_memory()[0]; tracemalloc.stop(); del copia     # x + 0.0 crea objetos float NUEVOS (si no, se compartirian y solo se contarian los punteros)
qv = Vector(q_l)
def cos_lista(a, b):
    d = na = nb = 0.0
    for x, y in zip(a, b): d += x * y; na += x * x; nb += y * y
    return d / math.sqrt(na * nb)
v_p = medir(lambda: top_k_cosine(qv, filas_v, 10)); v_l = medir(lambda: sorted(((i, cos_lista(q_l, r)) for i, r in enumerate(filas_l)), key=lambda p: -p[1])[:10])
assert [i for i, _ in top_k_cosine(qv, filas_v, 10)] == [i for i, _ in sorted(((i, cos_lista(q_l, r)) for i, r in enumerate(filas_l)), key=lambda p: -p[1])[:10]]
MD.append(f"\n### 8. Vectores: `array('d')` contiguo vs lista de floats ({N} vectores de {D} dimensiones, el tamano de los embeddings de AEGIS)\n\n| medida | Vector (array) | lista de floats |\n|---|---|---|\n| memoria de los {N} vectores | {mem_v/1e6:.1f} MB | {mem_l/1e6:.1f} MB ({mem_l/mem_v:.1f}x mas) |\n| top-10 por coseno (todas las filas) | {v_p*1000:.0f} ms (normas en cache, top-k con heap) | {v_l*1000:.0f} ms (una pasada por fila, ordenando todo) |\n\nAmbos dan el MISMO top-10 (comprobado). En Python puro el costo lo domina el producto punto, O(n d); para consultas de produccion se usa Qdrant (busqueda vectorial indexada), no este modulo.")
RES["vectores"] = {"mem_array": mem_v, "mem_lista": mem_l, "topk_array_s": v_p, "topk_lista_s": v_l}

Path(R / "benchmarks/resultados.json").write_text(json.dumps(RES, indent=1))
Path(R / "docs/BENCHMARKS_DS.md").write_text("# Benchmarks de `aegis.ds`\n\nGenerado por `benchmarks/bench_ds.py` (semilla fija, mejor de 3). " + ("Modo rapido." if RAPIDO else "") + "\n" + "\n".join(MD) + "\n")
print("LISTO: docs/BENCHMARKS_DS.md")
