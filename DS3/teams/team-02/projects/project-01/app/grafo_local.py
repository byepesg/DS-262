"""Respaldo LOCAL del grafo (sin Neo4j) con el Grafo propio (aegis.ds): construido desde el STIX de ATT&CK 20.1 con el MISMO esquema que carga Esteban
(USES, MITIGATED_BY, SUBTECHNIQUE_OF). Se usa solo si Neo4j no esta disponible; cuando el de Esteban funcione, manda Neo4j."""
import json
from aegis.ds import Graph, top_k
from . import config as C

_g: Graph | None = None
_meta: dict[str, dict] = {}

def _grafo() -> Graph:
    global _g
    if _g is not None: return _g
    stix = json.loads((C.RAIZ / "data/raw/enterprise-attack-20.1.json").read_text())["objects"]
    por = {o["id"]: o for o in stix}
    ext = lambda o: next((r["external_id"] for r in o.get("external_references", []) if r.get("source_name") == "mitre-attack"), None)  # noqa: E731
    vivo = lambda o: o and not o.get("revoked") and not o.get("x_mitre_deprecated")  # noqa: E731
    tipos = {"attack-pattern": "tecnica", "intrusion-set": "grupo", "malware": "software", "tool": "software", "course-of-action": "mitigacion"}
    g = Graph(directed=False)
    for o in stix:
        if o.get("type") in tipos and vivo(o) and ext(o): _meta[ext(o)] = {"nombre": o["name"], "tipo": tipos[o["type"]]}
    for r in stix:
        if r.get("type") != "relationship" or r.get("revoked"): continue
        s, d = por.get(r["source_ref"]), por.get(r["target_ref"])
        if not s or not d or not vivo(s) or not vivo(d) or not ext(s) or not ext(d): continue
        if r["relationship_type"] == "uses" and s["type"] in ("intrusion-set", "malware", "tool") and d["type"] == "attack-pattern": g.add_edge(ext(s), ext(d), 1.0, "USES")
        elif r["relationship_type"] == "mitigates" and s["type"] == "course-of-action" and d["type"] == "attack-pattern": g.add_edge(ext(d), ext(s), 0.5, "MITIGATED_BY")
        elif r["relationship_type"] == "subtechnique-of": g.add_edge(ext(s), ext(d), 0.2, "SUBTECHNIQUE_OF")
    _g = g
    return g

def expandir(ids: list[str]) -> dict | None:
    """Para las candidatas: actores (grupos y software) que usan varias de ellas, mitigaciones de la mejor, y la ruta de menor costo hasta una mitigacion."""
    try:
        g = _grafo(); ids = [i for i in ids if g.has_node(i)][:5]
        if not ids: return None
        uso: dict[str, list[str]] = {}
        for i in ids:
            for e in g.neighbors(i):
                if e.label == "USES": uso.setdefault(e.to, []).append(i)
        actores = [{"id": a, "nombre": _meta[a]["nombre"], "tipo": _meta[a]["tipo"], "tecnicas": ts, "n": len(ts)}
                   for a, ts in top_k(uso.items(), 12, key=lambda kv: (len(kv[1]), tuple(-ord(c) for c in kv[0])))]           # top-k con el heap propio; los empates se rompen por ID ascendente, igual que `ORDER BY n DESC, id` de Neo4j (asi las dos fuentes devuelven los mismos actores)
        mejor = ids[0]
        mitig = [{"id": e.to, "nombre": _meta[e.to]["nombre"]} for e in g.neighbors(mejor) if e.label == "MITIGATED_BY"]
        ruta = None
        if not mitig:                                                                       # sin mitigacion directa (p. ej. una subtecnica): se busca por el camino mas barato
            dist, prev = g.dijkstra(mejor)
            cand = [(d, n) for n, d in dist.items() if _meta.get(n, {}).get("tipo") == "mitigacion"]
            if cand:
                d, n = min(cand); ruta = g.shortest_path(mejor, n); mitig = [{"id": n, "nombre": _meta[n]["nombre"]}]
        return {"fuente": "local-STIX (aegis.ds.Graph)", "tecnica_principal": mejor, "actores": actores, "mitigaciones": mitig,
                "ruta_a_mitigacion": {"costo": round(ruta[0], 2), "camino": ruta[1]} if ruta else None,
                "alcance_2_saltos": sum(1 for _ in g.bfs(mejor, max_depth=2))}
    except Exception:
        return None


def nombres_tecnicas() -> dict[str, str]:
    _grafo(); return {k: v["nombre"] for k, v in _meta.items() if v["tipo"] == "tecnica"}
