"""Memoria de incidentes cerrados en Qdrant (coleccion `aegis_incidentes`, SEPARADA de `aegis_tecnicas` y con su propio token de acceso).
Un punto por ESTRUCTURA unica (misma lista de rasgos), con contadores por desenlace: 4 000 respaldos nocturnos iguales son un punto con 'visto 4 000 veces'.
Dos etapas: (1) Qdrant trae ~30 candidatos con su indice de vectores dispersos (rapido aunque haya millones); (2) se reordena EXACTO con el coseno de aegis.ds
y el IDF global, que se mantiene en Mongo (`rasgos_df`). Si Qdrant no responde, la API usa la busqueda por fuerza bruta de similares.py sobre Mongo.
Mongo guarda el REGISTRO de cada cierre (quien/cuando/nota, base de la auditoria); Qdrant guarda el INDICE de estructuras. Limite: actualizar un contador es leer-y-escribir (no atomico);
con pocos cierres por segundo no importa, con mucha concurrencia habria que serializar o llevar los contadores solo en Mongo."""
from __future__ import annotations

import hashlib
import math
import os
import uuid
import zlib

from qdrant_client import QdrantClient, models

from . import almacen, config as C, similares, tacticas

COLECCION = "aegis_incidentes"
VECTOR = "rasgos"
CANDIDATOS = int(os.environ.get("AEGIS_CANDIDATOS", "30"))
NORMALIZAR = os.environ.get("AEGIS_NORMALIZAR", "1") == "1"      # normaliza el vector (L2 de los pesos base) para que el producto punto de Qdrant se parezca mas al coseno
_q = None
AVISO_UMBRAL = 0.85      # por defecto, hasta calibrar: para AVISAR sin que el operador pregunte se exige mas parecido que para mostrar en la ficha (0.55). Medido a 1 M de puntos: deteccion ~90 %, falsa alarma ~3 %
AVISO_MIN = 0.70         # el umbral calibrado nunca baja de aqui
PODA = float(os.environ.get("AEGIS_PODA", "0.5"))   # 0 = sin poda. Por defecto 0.5: a 1 M de puntos baja p95 de 20,9 a 16,2 ms sin cambiar el acierto (97,0 %). Con p>0 la consulta a Qdrant omite los rasgos presentes en mas de p de las estructuras (listas enormes que casi no distinguen); el reordenamiento los sigue usando
_df_memo: dict = {"t": 0.0, "df": {}, "n": 0, "v": -1}
_version = 0             # sube con cada cierre/reapertura: invalida los avisos guardados
_avisos: dict[tuple, dict | None] = {}

def _qdrant() -> QdrantClient:
    global _q
    if _q is None: _q = QdrantClient(url=C.QDRANT_URL, api_key=C.token_qdrant("incidentes_rw"), timeout=5)
    return _q

def firma(rasgos: list[str]) -> str:
    return str(uuid.UUID(hashlib.sha1("|".join(sorted(rasgos)).encode()).hexdigest()[:32]))

def _dispersa(rasgos: list[str]) -> models.SparseVector:
    # indice = hash estable de 31 bits (colision despreciable a esta escala); valor = peso base de la familia (el IDF lo aplica Qdrant en la consulta)
    d = {zlib.crc32(f.encode()) & 0x7FFFFFFF: similares.PESO.get(f.split(":", 1)[0], 0.5) for f in rasgos}
    if NORMALIZAR:
        nrm = math.sqrt(sum(v * v for v in d.values())) or 1.0; d = {k: v / nrm for k, v in d.items()}
    return models.SparseVector(indices=list(d), values=list(d.values()))

def crear_coleccion(cliente: QdrantClient) -> None:
    """Operacion de ADMINISTRACION (clave maestra): scripts/crear_coleccion_incidentes.py."""
    if cliente.collection_exists(COLECCION): return
    cliente.create_collection(COLECCION, vectors_config={}, sparse_vectors_config={VECTOR: models.SparseVectorParams(index=models.SparseIndexParams(on_disk=True), modifier=models.Modifier.IDF)})

def _df_inc(rasgos: list[str], signo: int) -> None:
    from pymongo import UpdateOne
    ops = [UpdateOne({"_id": f}, {"$inc": {"df": signo}}, upsert=True) for f in rasgos] + [UpdateOne({"_id": "__n__"}, {"$inc": {"df": signo}}, upsert=True)]
    almacen.db().rasgos_df.bulk_write(ops, ordered=False)

def _df_todo(max_edad: float = 30.0) -> tuple[dict[str, int], int]:
    """df de TODOS los rasgos (unos miles: cabe de sobra) en memoria local, refrescado cada 30 s o al cambiar la memoria: cero viajes a Mongo por consulta."""
    import time
    if time.time() - _df_memo["t"] > max_edad or _df_memo["v"] != _version:
        docs = {d["_id"]: d.get("df", 0) for d in almacen.db().rasgos_df.find({"_id": {"$not": {"$regex": "^__(?!n__)"}}})}
        _df_memo.update(t=time.time(), n=docs.pop("__n__", 0), df=docs, v=_version)
    return _df_memo["df"], _df_memo["n"]

def _podar(q: list[str], df: dict[str, int], n: int) -> list[str]:
    if PODA <= 0 or n <= 0: return q
    keep = [f for f in q if df.get(f, 0) / n <= PODA]
    return keep or q                                           # nunca dejar la consulta vacia

def registrar(inc: dict, resultado: str, rasgos: list[str]) -> str:
    """Suma un cierre a su estructura (crea el punto si es nueva)."""
    global _version; _version += 1
    pid = firma(rasgos); got = _qdrant().retrieve(COLECCION, [pid], with_payload=True)
    if got:
        p = got[0].payload; p["conteo"][resultado] = p["conteo"].get(resultado, 0) + 1; p["n"] += 1; p["ejemplos"] = ([inc["id"]] + p.get("ejemplos", []))[:5]
        _qdrant().set_payload(COLECCION, {"conteo": p["conteo"], "n": p["n"], "ejemplos": p["ejemplos"], "ultimo": almacen.ahora().isoformat()}, points=[pid])
    else:
        _qdrant().upsert(COLECCION, [models.PointStruct(id=pid, vector={VECTOR: _dispersa(rasgos)}, payload={
            "firma": pid, "rasgos": rasgos, "conteo": {resultado: 1}, "n": 1, "titulo": inc["titulo"][:200], "ejemplos": [inc["id"]], "ultimo": almacen.ahora().isoformat(), "fuente": "organizacion"})])
        _df_inc(rasgos, +1)
    return pid

def quitar(incidente_id: str, resultado: str, rasgos: list[str]) -> None:
    """Deshace un cierre (reabrir): baja el contador; si la estructura queda en 0, borra el punto y sus df."""
    global _version; _version += 1
    pid = firma(rasgos); got = _qdrant().retrieve(COLECCION, [pid], with_payload=True)
    if not got: return
    p = got[0].payload; p["conteo"][resultado] = max(0, p["conteo"].get(resultado, 0) - 1); p["n"] -= 1
    if p["n"] <= 0: _qdrant().delete(COLECCION, models.PointIdsList(points=[pid])); _df_inc(rasgos, -1)
    else: _qdrant().set_payload(COLECCION, {"conteo": {k: v for k, v in p["conteo"].items() if v}, "n": p["n"], "ejemplos": [e for e in p.get("ejemplos", []) if e != incidente_id]}, points=[pid])

def buscar(inc: dict, k: int = 3, umbral: float = similares.UMBRAL) -> dict:
    q = similares.rasgos(inc)
    if not q: return {"casos": [], "abstiene": True, "motivo": "Este incidente no tiene técnicas ni etapas con las que comparar."}
    df, n = _df_todo()
    r = _qdrant().query_points(COLECCION, query=_dispersa(_podar(q, df, n)), using=VECTOR, limit=CANDIDATOS, with_payload=True)
    if not r.points: return {"casos": [], "abstiene": True, "motivo": "Todavía no hay incidentes cerrados con los que comparar."}
    return similares.reordenar(q, [{"rasgos": p.payload["rasgos"], "p": p.payload} for p in r.points], df, n, k=k, umbral=umbral)


def aviso(inc: dict) -> dict | None:
    """El caso pasado mas parecido a este incidente SI es lo bastante parecido como para avisar sin que el operador pregunte; None si no.
    Se guarda por (incidente, cuantos hallazgos tiene, hasta cuando, version de la memoria): se recalcula solo si el incidente crecio o la memoria cambio.
    Solo se revisan incidentes con 2+ etapas o riesgo alto: un hallazgo suelto de bajo riesgo no merece una consulta."""
    if len(inc.get("tacticas_en_orden", [])) < 2 and inc.get("riesgo", 0) < 60: return None
    clave = (inc["id"], inc["n_hallazgos"], inc["hasta"], _version, umbral_aviso())
    if clave in _avisos: return _avisos[clave]
    r = buscar(inc, k=1, umbral=umbral_aviso()); res = None if r["abstiene"] else r["casos"][0]
    if len(_avisos) > 5000: _avisos.clear()
    _avisos[clave] = res
    return res


# ---------- umbral del aviso, calibrado SIN etiquetas ----------
def nulo(rasgos: list[str], tec_tac: dict[str, list[str]], orden: dict[str, int], azar) -> list[str]:
    """Consulta NULA: misma forma que un incidente guardado (mismo numero de tecnicas) pero con tecnicas al azar. Mide cuanto se parece 'nada en particular' a la memoria."""
    k = sum(1 for f in rasgos if f.startswith("t:")); tecs = sorted(set(azar.sample(sorted(tec_tac), min(max(k, 1), len(tec_tac)))))
    tac: list[str] = []
    for t in sorted(tecs, key=lambda x: orden.get((tec_tac.get(x) or ["TA0000"])[0], 99)):
        for ta in tec_tac.get(t, [])[:1]:
            if ta not in tac: tac.append(ta)
    return similares.rasgos({"hallazgos": [{"tecnica": t, "accion": ""} for t in tecs], "tacticas_en_orden": tac,
                             "nivel": next((f[3:] for f in rasgos if f.startswith("nv:")), "")})

def calibrar_umbral(muestra: int = 300, cuantil: float = 0.999, semilla: int = 5) -> dict:
    """Umbral = cuantil (por defecto 99,9 %) de la similitud del mejor vecino de consultas NULAS, nunca menor que AVISO_MIN. Crece solo al crecer la memoria (mas puntos, vecinos mas cercanos al azar).
    No necesita saber que es 'visto' y que 'nunca visto': solo la memoria. Se guarda en Mongo (rasgos_df, doc __umbral__) y lo usa aviso(). Correrlo periodicamente: scripts/calibrar_umbral.py."""
    import random
    azar = random.Random(semilla); tt = tacticas.tecnica_tactica(); orden = {t["id"]: i for i, t in enumerate(tacticas.orden())}
    casos = list(almacen.db().incident_cases.aggregate([{"$sample": {"size": muestra}}, {"$project": {"_id": 0, "rasgos": 1}}]))
    if len(casos) < 20: return {"umbral": AVISO_UMBRAL, "motivo": f"muy pocos casos para calibrar ({len(casos)}); se usa el valor por defecto", "n": len(casos)}
    sims = []
    for c in casos: sims.append(_s1(nulo(c["rasgos"], tt, orden, azar)))
    sims.sort(); u = max(AVISO_MIN, sims[min(len(sims) - 1, int(len(sims) * cuantil))])
    almacen.db().rasgos_df.update_one({"_id": "__umbral__"}, {"$set": {"valor": round(u, 3), "n": _df_todo()[1], "fecha": almacen.ahora(), "cuantil": cuantil, "muestra": len(sims)}}, upsert=True)
    return {"umbral": round(u, 3), "n": _df_todo()[1], "cuantil": cuantil, "muestra": len(sims)}

def _s1(rasgos: list[str]) -> float:
    df, n = _df_todo()
    pts = _qdrant().query_points(COLECCION, query=_dispersa(_podar(rasgos, df, n)), using=VECTOR, limit=CANDIDATOS, with_payload=True).points
    if not pts: return 0.0
    r = similares.reordenar(rasgos, [{"rasgos": p.payload["rasgos"], "p": p.payload} for p in pts], df, n, k=1, umbral=0.0)
    return r["casos"][0]["similitud"] if r["casos"] else 0.0

_um = {"t": 0.0, "v": AVISO_UMBRAL}
def umbral_aviso() -> float:
    """Umbral calibrado (guardado en Mongo) o el valor por defecto; se relee cada 60 s."""
    import time
    if time.time() - _um["t"] > 60:
        try: d = almacen.db().rasgos_df.find_one({"_id": "__umbral__"}); _um["v"] = max(AVISO_MIN, float(d["valor"])) if d else AVISO_UMBRAL
        except Exception: _um["v"] = AVISO_UMBRAL
        _um["t"] = time.time()
    return _um["v"]
