"""Neo4j (el grafo de Esteban). Devuelve EXACTAMENTE la misma forma que app/grafo_local.expandir (el front y el LLM no distinguen la fuente):
{fuente, tecnica_principal, actores, mitigaciones, ruta_a_mitigacion, alcance_2_saltos}. Si Neo4j no esta disponible devuelve None y la API usa el grafo local."""
from . import config as C

_d = None
def _driver():
    global _d
    if _d is None:
        from neo4j import GraphDatabase
        _d = GraphDatabase.driver(C.NEO4J_URI, auth=("neo4j", C.secreto("neo4j_password.txt", "NEO4J_PASSWORD")), connection_timeout=2)
    return _d

TIPOS = {"Group": "grupo", "Software": "software", "Mitigation": "mitigacion", "Technique": "tecnica"}

# Tecnicas de la consulta que existen en el grafo (conserva el orden de las candidatas).
Q_EXISTEN = "MATCH (t:Technique) WHERE t.id IN $ids RETURN t.id AS id"
# Grupos y software que usan varias candidatas (Group/Software -[:USES]-> Technique; Group -[:USES]-> Software no entra: t es Technique).
Q_ACTORES = """MATCH (a)-[:USES]->(t:Technique) WHERE t.id IN $ids AND (a:Group OR a:Software)
RETURN a.id AS id, a.nombre AS nombre, [l IN labels(a) WHERE l IN ['Group','Software']][0] AS tipo, collect(DISTINCT t.id) AS tecnicas, count(DISTINCT t) AS n
ORDER BY n DESC, id LIMIT 12"""
Q_MITIGACIONES = "MATCH (:Technique {id: $id})-[:MITIGATED_BY]->(m:Mitigation) RETURN m.id AS id, m.nombre AS nombre ORDER BY id"
# Sin mitigacion directa (p. ej. una subtecnica): camino mas barato hasta una mitigacion. Costos como el grafo local: MITIGATED_BY 0.5, SUBTECHNIQUE_OF 0.2.
Q_RUTA = """MATCH p = (:Technique {id: $id})-[:SUBTECHNIQUE_OF|MITIGATED_BY*1..4]-(m:Mitigation)
WITH p, m, reduce(c = 0.0, r IN relationships(p) | c + CASE type(r) WHEN 'MITIGATED_BY' THEN 0.5 ELSE 0.2 END) AS costo
RETURN m.id AS id, m.nombre AS nombre, costo, [n IN nodes(p) | n.id] AS camino ORDER BY costo, length(p) LIMIT 1"""
Q_ALCANCE = "MATCH (:Technique {id: $id})-[*1..2]-(n) RETURN count(DISTINCT n) AS n"

def expandir(ids: list[str]) -> dict | None:
    try:
        with _driver().session() as s:
            ex = {r["id"] for r in s.run(Q_EXISTEN, ids=ids[:5])}
            ids = [i for i in ids[:5] if i in ex]
            if not ids: return None
            actores = [{"id": r["id"], "nombre": r["nombre"], "tipo": TIPOS.get(r["tipo"], "grupo"), "tecnicas": list(r["tecnicas"]), "n": r["n"]} for r in s.run(Q_ACTORES, ids=ids)]
            mejor = ids[0]
            mitig = [{"id": r["id"], "nombre": r["nombre"]} for r in s.run(Q_MITIGACIONES, id=mejor)]
            ruta = None
            if not mitig:
                r = s.run(Q_RUTA, id=mejor).single()
                if r: mitig = [{"id": r["id"], "nombre": r["nombre"]}]; ruta = {"costo": round(float(r["costo"]), 2), "camino": list(r["camino"])}
            alcance = s.run(Q_ALCANCE, id=mejor).single()["n"] + 1               # +1: la propia tecnica, como cuenta el BFS local
        return {"fuente": "neo4j", "tecnica_principal": mejor, "actores": actores, "mitigaciones": mitig, "ruta_a_mitigacion": ruta, "alcance_2_saltos": alcance}
    except Exception:
        return None
