"""Prueba de carga y de precisión de la memoria de incidentes (Qdrant dispersos + reordenar exacto) con datos SINTÉTICOS a gran escala.
Datos: familias de ataque = perfiles REALES de técnicas de 125 grupos de MITRE; cada incidente sintético es un subconjunto ruidoso del perfil de una familia (+ tácticas en orden, acciones, nivel).
Peor caso de espacio: cada incidente es un punto distinto (sin agrupar estructuras repetidas, que en la práctica reduce mucho).
Mide por tamaño de memoria: ingestión, latencia (Qdrant, Mongo, reordenar, total; p50/p95/p99), RAM y disco de Qdrant, y PRECISIÓN:
  - familia correcta en el top-1 / top-5 (consultas de familias vistas);
  - cuántas veces el mejor EXACTO (coseno con IDF sobre TODOS los puntos, scipy) cae entre los 30 candidatos de Qdrant (¿pierde algo la primera etapa?);
  - falsas alarmas: consultas de familias NUNCA vistas que igual devuelven 'se parece' (umbral de la ficha 0,55 y del aviso 0,75).
Límite: datos sintéticos con mis supuestos (ruido, distribución); prueba la mecánica y la escala, no el mundo real. Usa colección temporal (clave maestra) y la borra al final.
Uso: .venv/bin/python -I scripts/prueba_carga_memoria.py [tam1 tam2 ...]   (por defecto 10000 100000 1000000)"""
import collections
import json
import random
import re
import subprocess
import sys
import time
import warnings
from pathlib import Path

import numpy as np
import scipy.sparse as sp

warnings.filterwarnings("ignore")
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R))
from qdrant_client import QdrantClient, models  # noqa: E402

from app import almacen, config as C, memoria, similares, tacticas  # noqa: E402

TMP = "carga_incidentes_tmp"
rnd = random.Random(7)


def datos_mitre():
    stix = json.loads((R / "data/raw/enterprise-attack-20.1.json").read_text())["objects"]
    por = {o["id"]: o for o in stix}
    ext = lambda o: next((r["external_id"] for r in o.get("external_references", []) if r.get("source_name") == "mitre-attack"), None)  # noqa: E731
    vivo = lambda o: o and not o.get("revoked") and not o.get("x_mitre_deprecated")  # noqa: E731
    sh2id = {o["x_mitre_shortname"]: ext(o) for o in stix if o.get("type") == "x-mitre-tactic"}
    tec_tac = {ext(o): [sh2id[p["phase_name"]] for p in o.get("kill_chain_phases", []) if p["phase_name"] in sh2id] for o in stix if o.get("type") == "attack-pattern" and vivo(o) and ext(o)}
    g: dict[str, set[str]] = {}
    for r in stix:
        if r.get("type") == "relationship" and r["relationship_type"] == "uses" and not r.get("revoked"):
            s, d = por.get(r["source_ref"]), por.get(r["target_ref"])
            if s and d and s["type"] == "intrusion-set" and d["type"] == "attack-pattern" and vivo(s) and vivo(d) and ext(s) and ext(d): g.setdefault(ext(s), set()).add(ext(d))
    return {k: sorted(v) for k, v in g.items() if len(v) >= 10}, tec_tac


PERFIL, TEC_TAC = datos_mitre()
ORDEN = {t["id"]: i for i, t in enumerate(tacticas.orden())}
TODAS = sorted(TEC_TAC)
ACCIONES = ["process-start", "logged-in", "file-modified", "authentication-failure", "sudo", "network-connection", "registry-modified", "service-installed"]
FAMILIAS = sorted(PERFIL); rnd.shuffle(FAMILIAS)
NO_VISTAS = set(FAMILIAS[:13]); VISTAS = FAMILIAS[13:]                      # 13 familias nunca entran a la memoria


import os
MODO = os.environ.get("AEGIS_MODO", "familias")      # familias: subconjuntos al azar del perfil (difícil: dos incidentes de la misma familia se parecen poco)
#                                                      escenarios: repeticiones ruidosas de plantillas fijas (lo que ve un SOC: la misma herramienta, la misma secuencia)
TEMPL = {f: [rnd.sample(PERFIL[f], rnd.randint(4, 9)) for _ in range(5)] for f in FAMILIAS}


def incidente(fam, k=None, ruido=0.12):
    perfil = PERFIL[fam]; k = k or rnd.randint(3, 12); etq = fam
    if MODO == "escenarios":
        idx = rnd.randrange(5); base = TEMPL[fam][idx]; etq = f"{fam}#{idx}"
        tecs = {t for t in base if rnd.random() > (0.1 if k is None or ruido == 0.12 else 0.25)} | ({rnd.choice(TODAS)} if rnd.random() < ruido else set()) or {base[0]}
    else: tecs = {t if rnd.random() > ruido else rnd.choice(TODAS) for t in rnd.sample(perfil, min(k, len(perfil)))}
    tac = []
    for t in sorted(tecs, key=lambda x: ORDEN.get((TEC_TAC.get(x) or ["TA0000"])[0], 99)):
        for ta in TEC_TAC.get(t, [])[:1]:
            if ta not in tac: tac.append(ta)
    if len(tac) > 1 and rnd.random() < .2: i = rnd.randrange(len(tac) - 1); tac[i], tac[i + 1] = tac[i + 1], tac[i]
    return {"_etq": etq, "nivel": rnd.choices(["bajo", "medio", "alto", "critico"], [3, 4, 3, 2])[0], "tacticas_en_orden": tac,
            "hallazgos": [{"tecnica": t, "accion": ACCIONES[(ORDEN.get((TEC_TAC.get(t) or ["TA0000"])[0], 0) + len(t)) % len(ACCIONES)]} for t in sorted(tecs)]}


def pct(xs, p): xs = sorted(xs); return xs[min(len(xs) - 1, int(len(xs) * p))]


def docker(cmd):
    try: return subprocess.run(["newgrp", "docker"], input=cmd + "\n", capture_output=True, text=True, timeout=60).stdout.strip()
    except Exception: return "?"


def main(tamanos):
    c = QdrantClient(url=C.QDRANT_URL, api_key=C.secreto("qdrant_api_key.txt", "QDRANT_API_KEY"), timeout=120)
    if c.collection_exists(TMP): c.delete_collection(TMP)
    c.create_collection(TMP, vectors_config={}, sparse_vectors_config={memoria.VECTOR: models.SparseVectorParams(index=models.SparseIndexParams(on_disk=True), modifier=models.Modifier.IDF)})
    c.create_payload_index(TMP, "familia", models.PayloadSchemaType.KEYWORD)
    vocab: dict[str, int] = {}; df: collections.Counter = collections.Counter(); filas_i, filas_j = [], []; fam_de: list[str] = []
    n = 0; informe = []
    try:
        for destino in tamanos:
            t0 = time.perf_counter(); lote = []
            while n < destino:
                fam = rnd.choice(VISTAS); inc = incidente(fam); r = similares.rasgos(inc); fam = inc['_etq']; fam_de.append(fam)
                for f in r:
                    df[f] += 1; filas_i.append(n); filas_j.append(vocab.setdefault(f, len(vocab)))
                lote.append(models.PointStruct(id=n, vector={memoria.VECTOR: memoria._dispersa(r)}, payload={"familia": fam, "rasgos": r, "conteo": {"confirmado": 1}, "n": 1, "titulo": fam, "ejemplos": [str(n)]}))
                n += 1
                if len(lote) == 1000: c.upsert(TMP, lote, wait=False); lote = []
            if lote: c.upsert(TMP, lote, wait=False)
            while True:                                                           # esperar a que Qdrant termine de indexar
                info = c.get_collection(TMP)
                if info.points_count >= n and str(info.status).lower().endswith("green"): break
                time.sleep(1)
            t_ing = time.perf_counter() - t0
            # --- exacto: coseno con IDF sobre TODOS los puntos
            idf = np.zeros(len(vocab))
            for f, j in vocab.items(): idf[j] = np.log((n + 1) / (df[f] + .5)) + 1
            peso = np.array([similares.PESO.get(f.split(":", 1)[0], .5) for f in sorted(vocab, key=vocab.get)])
            X = sp.csr_matrix((np.ones(len(filas_i)), (filas_i, filas_j)), shape=(n, len(vocab))) @ sp.diags(peso * idf)
            X = sp.diags(1 / np.maximum(np.sqrt(X.multiply(X).sum(axis=1)).A1, 1e-12)) @ X
            # --- consultas
            consultas = [(f, incidente(f, k=rnd.choice([3, 5, 8]), ruido=.1)) for f in rnd.choices(VISTAS, k=300)] + [(f, incidente(f, k=rnd.choice([3, 5, 8]), ruido=.1)) for f in rnd.choices(sorted(NO_VISTAS), k=100)]
            consultas = [(inc["_etq"] if f not in NO_VISTAS else f, inc) for f, inc in consultas]
            simv, simn = [], []; tq, tm, tr, tt = [], [], [], []; ok1 = ok5 = en_cand = hay = 0; vistas = nov = alarma55 = alarma75 = det55 = det75 = 0
            for fam, inc in consultas:
                q = similares.rasgos(inc); t0 = time.perf_counter()
                pts = c.query_points(TMP, query=memoria._dispersa(q), using=memoria.VECTOR, limit=memoria.CANDIDATOS, with_payload=True).points; t1 = time.perf_counter()
                dfq = {d["_id"]: d["df"] for d in almacen.db().rasgos_df.find({"_id": {"$in": sorted(set(q).union(*[p.payload["rasgos"] for p in pts]))}})}; t2 = time.perf_counter()   # coste real de la consulta a Mongo (los valores usados abajo son los globales de esta prueba)
                dfg = {f: df[f] for f in set(q).union(*[p.payload["rasgos"] for p in pts])}
                r = similares.reordenar(q, [{"rasgos": p.payload["rasgos"], "p": {**p.payload, "firma": str(p.id), "familia": p.payload["familia"]}} for p in pts], dfg, n, k=5, umbral=0.0); t3 = time.perf_counter()
                tq.append(t1 - t0); tm.append(t2 - t1); tr.append(t3 - t2); tt.append(t3 - t0)
                cs = r["casos"]; top = cs[0] if cs else None
                (simn if fam in NO_VISTAS else simv).append(top["similitud"] if top else 0.0)
                if fam in NO_VISTAS:
                    nov += 1; alarma55 += bool(top and top["similitud"] >= .55); alarma75 += bool(top and top["similitud"] >= .75)
                    continue
                vistas += 1; fam_p = {str(p.id): p.payload["familia"] for p in pts}
                ok1 += bool(top and fam_p[top["firma"]] == fam); ok5 += any(fam_p[x["firma"]] == fam for x in cs[:5])
                det55 += bool(top and top["similitud"] >= .55); det75 += bool(top and top["similitud"] >= .75)
                qv = sp.csr_matrix(([max(1, 0) * similares.PESO.get(f.split(":", 1)[0], .5) * (idf[vocab[f]] if f in vocab else 1.0) for f in q if f in vocab], ([0] * len([f for f in q if f in vocab]), [vocab[f] for f in q if f in vocab])), shape=(1, len(vocab)))
                if qv.nnz:
                    sc = (X @ qv.T).toarray().ravel(); mejor = int(sc.argmax()); en_cand += mejor in {p.id for p in pts}; hay += 1
            ram = docker('docker stats --no-stream --format "{{.MemUsage}}" aegis-qdrant-1'); disco = docker("docker exec aegis-qdrant-1 du -sh /qdrant/storage")
            fila = {"puntos": n, "ingesta_pts_s": round(n / t_ing if destino == tamanos[0] else (destino - (tamanos[tamanos.index(destino) - 1])) / t_ing), "p50_ms": round(1000 * pct(tt, .5), 1), "p95_ms": round(1000 * pct(tt, .95), 1), "p99_ms": round(1000 * pct(tt, .99), 1),
                    "qdrant_p50_ms": round(1000 * pct(tq, .5), 1), "mongo_p50_ms": round(1000 * pct(tm, .5), 1), "rerank_p50_ms": round(1000 * pct(tr, .5), 1), "ram": ram, "disco": disco.split()[0] if disco else "?",
                    "top1_familia": round(ok1 / vistas, 3), "top5_familia": round(ok5 / vistas, 3), "mejor_exacto_en_30_candidatos": round(en_cand / max(1, hay), 3),
                    "deteccion_055": round(det55 / vistas, 3), "falsa_alarma_055": round(alarma55 / nov, 3), "deteccion_075": round(det75 / vistas, 3), "falsa_alarma_075": round(alarma75 / nov, 3),
                    "curva_umbral": {str(u): [round(sum(x >= u for x in simv) / len(simv), 3), round(sum(x >= u for x in simn) / len(simn), 3)] for u in (0.3, 0.4, 0.5, 0.55, 0.6, 0.65, 0.7, 0.75, 0.8, 0.85, 0.9)}}
            print(json.dumps(fila, ensure_ascii=False), flush=True); informe.append(fila)
    finally:
        c.delete_collection(TMP)
    (R / f"data/prueba_carga_memoria_{MODO}.json").write_text(json.dumps(informe, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main([int(x) for x in sys.argv[1:]] or [10_000, 100_000, 1_000_000])
