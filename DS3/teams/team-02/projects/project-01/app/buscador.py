"""Busqueda: consulta -> vector -> Qdrant -> candidatas, agrupadas por FAMILIA (padre + subtecnicas) para no perder los ~9 puntos que son solo granularidad."""
from qdrant_client import QdrantClient
from . import cache, config as C, embedder

_q = None
def _qdrant():
    global _q
    if _q is None: _q = QdrantClient(url=C.QDRANT_URL, api_key=C.token_qdrant("tecnicas_ro"), timeout=5)
    return _q

def buscar(consulta: str, k: int = 10) -> dict:
    consulta = " ".join(consulta.split())[:2000]
    if not consulta: raise ValueError("consulta vacia")
    previa = cache.leer(consulta, k)
    if previa: return {**previa, "cache": True}
    v = embedder.embeber([consulta])[0]
    pts = _qdrant().query_points(C.COLECCION, query=v, limit=k, with_payload=True).points
    cand = [{"rango": i + 1, "id": p.payload["entity_id"], "nombre": p.payload["nombre"], "puntaje": round(p.score, 4), "subtecnica": p.payload["es_subtecnica"], "padre": p.payload["padre"],
             "tacticas": p.payload["tacticas_nombre"], "plataformas": p.payload["plataformas"]} for i, p in enumerate(pts)]
    fam = {}
    for c in cand:
        f = c["padre"] or c["id"]; g = fam.setdefault(f, {"familia": f, "mejor": c, "miembros": []}); g["miembros"].append({"id": c["id"], "nombre": c["nombre"], "rango": c["rango"]})
    res = {"consulta": consulta, "modelo": C.MODELO, "candidatas": cand, "familias": list(fam.values()), "cache": False}
    cache.guardar(consulta, k, {k_: v_ for k_, v_ in res.items() if k_ != "cache"})
    return res
