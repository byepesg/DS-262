"""¿La búsqueda en dos etapas (Qdrant dispersos + reordenar exacto) da lo mismo que la fuerza bruta? Y ¿reconoce ataques con casos dedupicados por estructura?
Usa una colección TEMPORAL (clave maestra; no toca aegis_incidentes) con los incidentes de la semilla 1 como memoria y consulta con la 2025 (datos sintéticos: cota optimista).
Uso: .venv/bin/python -I scripts/evaluar_memoria_qdrant.py"""
import collections
import sys
import time
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R)); sys.path.insert(0, str(R / "scripts"))
from qdrant_client import QdrantClient, models  # noqa: E402

from app import config as C, memoria, similares  # noqa: E402
from evaluar_similares import caso, incidentes_con_desenlace  # noqa: E402

TMP = "eval_incidentes_tmp"
c = QdrantClient(url=C.QDRANT_URL, api_key=C.secreto("qdrant_api_key.txt", "QDRANT_API_KEY"), timeout=30)
if c.collection_exists(TMP): c.delete_collection(TMP)
c.create_collection(TMP, vectors_config={}, sparse_vectors_config={memoria.VECTOR: models.SparseVectorParams(index=models.SparseIndexParams(on_disk=True), modifier=models.Modifier.IDF)})
mem, prueba = incidentes_con_desenlace(1), incidentes_con_desenlace(2025)
est: dict[str, dict] = {}
for i, res in mem:
    r = similares.rasgos(i); e = est.setdefault(memoria.firma(r), {"rasgos": r, "conteo": collections.Counter(), "titulo": i["titulo"]}); e["conteo"][res] += 1
print(f"memoria: {len(mem)} incidentes cerrados -> {len(est)} estructuras únicas ({len(mem) / len(est):.1f} incidentes por estructura)")
c.upsert(TMP, [models.PointStruct(id=k, vector={memoria.VECTOR: memoria._dispersa(e["rasgos"])}, payload={"rasgos": e["rasgos"], "conteo": dict(e["conteo"]), "n": sum(e["conteo"].values()), "titulo": e["titulo"]}) for k, e in est.items()], wait=True)
df: dict[str, int] = collections.Counter()
for e in est.values(): df.update(set(e["rasgos"]))
brute = [caso(i, res) for i, res in mem]; firma_de = {c["incidente_id"]: memoria.firma(c["rasgos"]) for c in brute}
for k_, e_ in est.items(): pass
def procesar(sem_inc, df_, n_):
    filas = []
    for i, real in sem_inc:
        q = similares.rasgos(i)
        t0 = time.perf_counter(); pts = c.query_points(TMP, query=memoria._dispersa(q), using=memoria.VECTOR, limit=memoria.CANDIDATOS, with_payload=True).points
        r2 = similares.reordenar(q, [{"rasgos": p.payload["rasgos"], "p": {**p.payload, "firma": str(p.id)}} for p in pts], df_, n_, k=3, umbral=0.55); dt2 = time.perf_counter() - t0
        t0 = time.perf_counter(); r1 = similares.parecidos(i, brute, k=1, umbral=0.55); dt1 = time.perf_counter() - t0
        filas.append((real, r1, r2, dt1, dt2))
    return filas
F = procesar(prueba, dict(df), len(est)); tot = len(F)
mismo = sum((r1["abstiene"] and r2["abstiene"]) or (not r1["abstiene"] and not r2["abstiene"] and firma_de[r1["casos"][0]["id"]] == r2["casos"][0]["firma"]) for _, r1, r2, _, _ in F)
print(f"consultas de prueba (semilla 2025): {tot}")
print(f"  mismo vecino más cercano (misma estructura) que la fuerza bruta, o ambos se abstienen: {mismo}/{tot} ({mismo / tot:.1%})")
print(f"  latencia media: dos etapas con Qdrant {1000 * sum(f[4] for f in F) / tot:.1f} ms; fuerza bruta {1000 * sum(f[3] for f in F) / tot:.1f} ms (con solo {len(mem)} casos / {len(est)} estructuras)")
def frac(x): return x["conteo"].get("confirmado", 0) / x["veces"]
reglas = {
  "A: la estructura más parecida es mayoritariamente confirmada": lambda r: (not r["abstiene"]) and frac(r["casos"][0]) >= 0.5,
  "B: alguna de las 3 más parecidas es mayoritariamente confirmada": lambda r: (not r["abstiene"]) and any(frac(x) >= 0.5 for x in r["casos"]),
  "C: alguna de las 3 tiene algún confirmado (>0)": lambda r: (not r["abstiene"]) and any(frac(x) > 0 for x in r["casos"]),
  "D: voto ponderado por veces (la regla anterior)": lambda r: (not r["abstiene"]) and sum(x["conteo"].get("confirmado", 0) for x in r["casos"]) * 2 > sum(x["veces"] for x in r["casos"]),
}
print("  reconocer ataques, según la regla con que se resume (semilla 2025):")
for nom, f in reglas.items():
    tp = sum(f(r2) and real == "confirmado" for real, _, r2, _, _ in F); fp = sum(f(r2) and real != "confirmado" for real, _, r2, _, _ in F); fn = sum((not f(r2)) and real == "confirmado" for real, _, r2, _, _ in F)
    print(f"    {nom}: avisa {tp + fp}, acierta {tp}, no reconoce {fn}; precisión {tp / max(1, tp + fp):.0%}, recall {tp / max(1, tp + fn):.0%}")
c.delete_collection(TMP)
