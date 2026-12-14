"""Afina la memoria de incidentes con protocolo limpio: se AJUSTA con un conjunto de consultas (A) y se REPORTA con otro distinto (B), sobre la misma memoria.
Tres afinaciones, en los dos modos de datos (familias = difícil, escenarios = lo que ve un SOC):
  A) VELOCIDAD: poda de rasgos comunes en la consulta a Qdrant y número de candidatos (a 100 000 puntos): latencia y acuerdo con la búsqueda completa.
  B) PESOS por familia de rasgo (técnica, padre, táctica, transición, acción, nivel): AUC con que la similitud separa 'ya visto' de 'nunca visto' y acierto del vecino más cercano (a 20 000 puntos).
  C) UMBRAL del aviso: fijo 0,75 contra calibrado SIN etiquetas con consultas nulas (técnicas al azar del mismo tamaño): en producción no hay etiquetas de 'visto/no visto', pero sí se pueden fabricar nulos.
Datos sintéticos con mis supuestos: prueban la mecánica y la sensibilidad, no el mundo real. Uso: AEGIS_MODO=escenarios .venv/bin/python -I scripts/afinar_memoria.py [A B C]"""
import collections
import os
import random
import sys
import time
import warnings
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R)); sys.path.insert(0, str(R / "scripts"))
import prueba_carga_memoria as P  # noqa: E402
from qdrant_client import QdrantClient, models  # noqa: E402

from app import config as C, memoria, similares  # noqa: E402

TMP = "afinar_tmp"; MODO = P.MODO
cli = QdrantClient(url=C.QDRANT_URL, api_key=C.secreto("qdrant_api_key.txt", "QDRANT_API_KEY"), timeout=120)


class Memoria:
    def __init__(self, n):
        if cli.collection_exists(TMP): cli.delete_collection(TMP)
        cli.create_collection(TMP, vectors_config={}, sparse_vectors_config={memoria.VECTOR: models.SparseVectorParams(index=models.SparseIndexParams(on_disk=True), modifier=models.Modifier.IDF)})
        P.rnd.seed(11); self.df = collections.Counter(); self.n = n; self.etq = {}; lote = []
        for i in range(n):
            inc = P.incidente(P.rnd.choice(P.VISTAS)); r = similares.rasgos(inc); self.etq[i] = inc["_etq"]; self.df.update(r)
            lote.append(models.PointStruct(id=i, vector={memoria.VECTOR: memoria._dispersa(r)}, payload={"rasgos": r, "conteo": {"confirmado": 1}, "n": 1, "titulo": inc["_etq"], "ejemplos": [str(i)]}))
            if len(lote) == 1000: cli.upsert(TMP, lote, wait=False); lote = []
        if lote: cli.upsert(TMP, lote, wait=False)
        while True:
            info = cli.get_collection(TMP)
            if info.points_count >= n and str(info.status).lower().endswith("green"): break
            time.sleep(.5)

    def consultar(self, inc, cand=30, poda=0.0):
        q = similares.rasgos(inc); qq = [f for f in q if self.df.get(f, 0) / self.n <= poda] or q if poda > 0 else q
        t0 = time.perf_counter(); pts = cli.query_points(TMP, query=memoria._dispersa(qq), using=memoria.VECTOR, limit=cand, with_payload=True).points
        dfl = {f: self.df[f] for f in set(q).union(*[p.payload["rasgos"] for p in pts])}
        r = similares.reordenar(q, [{"rasgos": p.payload["rasgos"], "p": {**p.payload, "firma": str(p.id)}} for p in pts], dfl, self.n, k=3, umbral=0.0)
        dt = time.perf_counter() - t0; cs = r["casos"]
        return {"s1": cs[0]["similitud"] if cs else 0.0, "id1": int(cs[0]["firma"]) if cs else -1, "dt": dt}


def conjunto(semilla, seen=500, unseen=250):
    P.rnd.seed(semilla); out = []
    for f in P.rnd.choices(P.VISTAS, k=seen):
        inc = P.incidente(f, k=P.rnd.choice([3, 5, 8]), ruido=.1); out.append((inc["_etq"], True, inc))
    for f in P.rnd.choices(sorted(P.NO_VISTAS), k=unseen): out.append((f, False, P.incidente(f, k=P.rnd.choice([3, 5, 8]), ruido=.1)))
    return out


def nulo(inc):
    k = len(inc["hallazgos"]); tecs = sorted(set(P.rnd.sample(P.TODAS, k)))
    tac = []
    for t in sorted(tecs, key=lambda x: P.ORDEN.get((P.TEC_TAC.get(x) or ["TA0000"])[0], 99)):
        for ta in P.TEC_TAC.get(t, [])[:1]:
            if ta not in tac: tac.append(ta)
    return {"nivel": inc["nivel"], "tacticas_en_orden": tac, "hallazgos": [{"tecnica": t, "accion": P.ACCIONES[(P.ORDEN.get((P.TEC_TAC.get(t) or ["TA0000"])[0], 0) + len(t)) % len(P.ACCIONES)]} for t in tecs]}


def auc(pos, neg): pos, neg = np.array(pos), np.array(neg); return float((pos[:, None] > neg[None, :]).mean() + .5 * (pos[:, None] == neg[None, :]).mean())
def pct(xs, p): xs = sorted(xs); return xs[min(len(xs) - 1, int(len(xs) * p))]


def afinar_velocidad(n=100_000):
    m = Memoria(n); C_ = conjunto(101, 300, 0)
    base = [m.consultar(i, 30, 0.0) for _, _, i in C_]
    print(f"\n[A] VELOCIDAD en {n} puntos, modo {MODO}: latencia total (Qdrant + reordenar) y acuerdo del vecino #1 con la búsqueda completa (30 candidatos, sin poda)")
    for cand, poda in [(30, 0.0), (30, .5), (30, .3), (30, .2), (30, .1), (30, .05), (15, .2), (15, .1), (50, .1)]:
        t = [m.consultar(i, cand, poda) for _, _, i in C_]; dts = [x["dt"] for x in t]
        acu = np.mean([a["id1"] == b["id1"] for a, b in zip(t, base)]); ac = np.mean([m.etq[x["id1"]] == e for x, (e, _, _) in zip(t, C_)])
        print(f"  candidatos={cand:3d} poda={poda:4.2f}: p50 {1000 * pct(dts, .5):5.1f} ms  p95 {1000 * pct(dts, .95):5.1f} ms  acuerdo con completa {acu:5.1%}  acierto vecino#1 {ac:5.1%}")


def afinar_pesos(n=20_000):
    print(f"\n[B] PESOS en {n} puntos, modo {MODO}: AUC (visto vs nunca visto) y acierto del vecino #1; ajuste con conjunto A, reporte con conjunto B")
    base = dict(similares.PESO); A = conjunto(201); Bq = conjunto(202); res = []
    grid = {"base": {}, "sin_orden (tr=0)": {"tr": 0}, "orden x2 (tr=1.4)": {"tr": 1.4}, "sin_accion (ac=0)": {"ac": 0}, "sin_nivel (nv=0)": {"nv": 0}, "tecnica x1.5": {"t": 1.5}, "tactica baja (ta=.4)": {"ta": .4},
            "solo tecnicas (ta=tr=ac=nv=0)": {"ta": 0, "tr": 0, "ac": 0, "nv": 0}, "orden+tecnica (ac=nv=0)": {"ac": 0, "nv": 0}}
    for nom, cambios in grid.items():
        similares.PESO.clear(); similares.PESO.update({**base, **cambios}); m = Memoria(n); fila = []
        for conj in (A, Bq):
            r = [(e, v, m.consultar(i)) for e, v, i in conj]
            pos = [x["s1"] for e, v, x in r if v]; neg = [x["s1"] for e, v, x in r if not v]
            fila += [auc(pos, neg), np.mean([m.etq[x["id1"]] == e for e, v, x in r if v])]
        res.append((nom, *fila)); print(f"  {nom:32s} A: AUC {fila[0]:.3f} acierto {fila[1]:5.1%} | B: AUC {fila[2]:.3f} acierto {fila[3]:5.1%}", flush=True)
    similares.PESO.clear(); similares.PESO.update(base)
    mejor = max(res, key=lambda r: r[1] + r[2]); print(f"  mejor según A (AUC+acierto): '{mejor[0]}' -> en B: AUC {mejor[3]:.3f}, acierto {mejor[4]:.1%} (base en B: AUC {res[0][3]:.3f}, acierto {res[0][4]:.1%})")


def afinar_umbral(n):
    m = Memoria(n); A = conjunto(301); Bq = conjunto(302); P.rnd.seed(303)
    nulos = [m.consultar(nulo(i))["s1"] for _, v, i in A if v][:300]
    ra = [(v, m.consultar(i)["s1"]) for _, v, i in A]; rb = [(v, m.consultar(i)["s1"]) for _, v, i in Bq]
    def tasas(rs, u): v = [s for vv, s in rs if vv]; nn = [s for vv, s in rs if not vv]; return np.mean([s >= u for s in v]), np.mean([s >= u for s in nn])
    # umbral por falsa alarma objetivo 5 % medido con A (con etiquetas: solo posible en el laboratorio)
    cand = np.linspace(.3, .99, 70); u_a = next(u for u in cand if tasas(ra, u)[1] <= .05)
    print(f"\n[C] UMBRAL en {n} puntos, modo {MODO} (AUC visto/nunca visto en B: {auc([s for v, s in rb if v], [s for v, s in rb if not v]):.3f})")
    print(f"  {'regla':44s} {'umbral':>6s} | B: detección  falsa alarma")
    for nom, u in [("fijo 0,75", .75), ("fijo 0,55 (el de la ficha)", .55), (f"nulo p95 (sin etiquetas)", pct(nulos, .95)), (f"nulo p99 (sin etiquetas)", pct(nulos, .99)), ("nulo p99.9 (sin etiquetas)", pct(nulos, .999)), ("ajustado en A a 5 % de falsa alarma (con etiquetas)", u_a)]:
        d, f = tasas(rb, u); print(f"  {nom:44s} {u:6.3f} |   {d:6.1%}       {f:6.1%}")


if __name__ == "__main__":
    pasos = sys.argv[1:] or ["A", "B", "C"]
    try:
        if "A" in pasos: afinar_velocidad(100_000)
        if "B" in pasos: afinar_pesos(20_000)
        if "C" in pasos:
            for n in (10_000, 100_000): afinar_umbral(n)
    finally:
        if cli.collection_exists(TMP): cli.delete_collection(TMP)
