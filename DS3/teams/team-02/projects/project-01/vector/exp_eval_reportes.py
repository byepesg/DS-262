#!/usr/bin/env python3
"""Evaluacion LIMPIA (sin correcciones): sinteticos con IC de Wilson + TRAM con IC por informe y por tecnica: examen EXTERNO y HUMANO: TRAM2 (CTID/MITRE, Apache-2.0): frases de informes CTI reales etiquetadas por expertos (single_label.json). Solo 50 tecnicas, ingles, tercera persona.
Filtros anti-fuga: se quitan las frases casi iguales a algun ejemplo de entrenamiento (5-gramas) o a un ejemplo de procedimiento de ATT&CK. Busqueda sobre las 706 tecnicas (candidatos abiertos).
Modelos: Qwen3 ep1 (antes), op10 ep3 (docs oficiales), enr ep3 (docs enriquecidos). IC al 95 % por bootstrap. C NO se toca. Uso: .venv/bin/python -I vector/exp_tram.py"""
import json, re, sys
from collections import Counter
from pathlib import Path
import numpy as np, torch
sys.path.insert(0, str(Path(__file__).parent))
R = Path(__file__).parent.parent
from expansion import _cargar
from local_eval import tec
from sentence_transformers import SentenceTransformer
sl = json.loads((R / "data/externo/tram_repo/data/tram2-data/single_label.json").read_text())
ents = json.load(open(R / "colab/bundle_q/ents.json")); ix = {e: i for i, e in enumerate(ents)}
norm = lambda t: re.sub(r"\s+", " ", t.lower()).strip()  # noqa: E731
def ngr(t, n=5):
    w = re.findall(r"\w+", t.lower()); return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}
corpus = [r["anchor"] for r in map(json.loads, open(R / "data/ft/train.jsonl"))] + [s for l in _cargar()["proc"].values() for s in l]
G = set().union(*(ngr(t) for t in corpus))
vistos, filas, sin_id, fuga = set(), [], 0, 0
DOCS = []
for x in sl:
    t = norm(x["text"])
    if t in vistos: continue
    vistos.add(t)
    if x["label"] not in ix: sin_id += 1; continue
    g = ngr(x["text"])
    if g and len(g & G) / len(g) >= 0.5: fuga += 1; continue
    filas.append((x["text"], x["label"])); DOCS.append(x["doc_title"])
print(f"single_label: {len(sl)} filas | unicas {len(vistos)} | ID inexistente en v20.1: {sin_id} | quitadas por solape con entrenamiento/ATT&CK: {fuga} | examen final: {len(filas)} frases, {len({l for _, l in filas})} tecnicas", flush=True)
T, L = [t for t, _ in filas], [l for _, l in filas]
fam = lambda e: e.split(".")[0]  # noqa: E731
def acep(lab): return {lab, fam(lab)} | {e for e in ents if e.startswith(lab + ".")}
def metricas(S, restr=None):
    S = S.copy()
    if restr is not None: S[:, [i for i in range(len(ents)) if i not in restr]] = -1e9
    o = np.argsort(-S, axis=1); r1, r3, r10, pc, mrr = [], [], [], [], []
    for oo, lab in zip(o, L):
        top = [ents[i] for i in oo[:10]]
        r1.append(top[0] == lab); r3.append(lab in top[:3]); r10.append(lab in top); pc.append(any(t in acep(lab) for t in top))
        mrr.append(next((1 / (i + 1) for i, t in enumerate(top) if t == lab), 0))
    return [np.array(v, dtype=float) for v in (r1, r3, r10, pc, mrr)]
def ic(v, B=1000, rng=np.random.default_rng(7)):
    m = np.array([v[rng.integers(0, len(v), len(v))].mean() for _ in range(B)]); return f"{v.mean()*100:5.1f}% [{np.percentile(m, 2.5)*100:4.1f}-{np.percentile(m, 97.5)*100:4.1f}]"
INS = "Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
sys.path.insert(0, str(R / "colab")); from modal_lora import app, embeber
nombre = sys.argv[1]; D = np.load(R / f"data/ft/{nombre}/E_enr.npy")
OP = json.loads((R / "tests/espanol/consultas_operador.json").read_text()); AL = json.loads((R / "tests/espanol/alertas_deepseek.json").read_text())
with app.run():
    Qo = np.array(embeber.remote(nombre, [a["consulta"] for a in OP], INS), dtype=np.float32); Qa = np.array(embeber.remote(nombre, [a["alerta"] for a in AL], INS), dtype=np.float32)
    Qt = np.concatenate([np.array(embeber.remote(nombre, T[i:i + 1000], INS), dtype=np.float32) for i in range(0, len(T), 1000)])
np.save(R / f"data/ft/{nombre}/Q_examen.npy", np.concatenate([Qo, Qa])); np.save(R / f"data/ft/{nombre}/Q_tram.npy", Qt)
def hits(S, labs):
    o = np.argsort(-S, axis=1)[:, :10]; li = np.array([ix[l] for l in labs]); return (o[:, 0] == li).astype(float), (o == li[:, None]).any(1).astype(float)
def wilson(k, n, z=1.96):
    p = k / n; c = (p + z * z / (2 * n)) / (1 + z * z / n); m = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n); return f"{p*100:5.1f}% [{(c-m)*100:4.1f}-{(c+m)*100:4.1f}]"
print(f"=== {nombre} (dim {D.shape[1]}), SIN correcciones")
for nom, q, it in (("OPERADOR (sintetico)", Qo, OP), ("ALERTAS (sintetico)", Qa, AL)):
    t1, t10 = hits(q @ D.T, [a["tecnica"] for a in it]); print(f"  {nom:<22} top-10 {wilson(int(t10.sum()), 120)} | top-1 {wilson(int(t1.sum()), 120)}   (Wilson 95 %)")
docs = np.array(DOCS); tec_ = np.array(L)
def ic_cluster(v, grupos, B=2000, rng=np.random.default_rng(7)):
    u = np.unique(grupos); idx = {g: np.where(grupos == g)[0] for g in u}; m = []
    for _ in range(B):
        g = rng.choice(u, len(u)); m.append(np.concatenate([v[idx[x]] for x in g]).mean())
    return f"{v.mean()*100:5.1f}% [{np.percentile(m, 2.5)*100:4.1f}-{np.percentile(m, 97.5)*100:4.1f}]"
t1, t10 = hits(Qt @ D.T, L); pc = np.array([any(e == l or e.startswith(l + ".") or l.startswith(e + ".") or e.split(".")[0] == l for e in [ents[j] for j in np.argsort(-(Qt[k] @ D.T))[:10]]) for k, l in enumerate(L)], float)
print(f"  TRAM humano ({len(T)} frases, {len(set(DOCS))} informes, {len(set(L))} tecnicas):")
print(f"     top-10 {ic_cluster(t10, docs)} (informes) | {ic_cluster(t10, tec_)} (tecnicas)")
print(f"     top-1  {ic_cluster(t1, docs)} (informes) | {ic_cluster(t1, tec_)} (tecnicas)")
dev_inf = set(json.load(open(R / "data/externo/tram_dev_informes.json"))); test = np.array([d not in dev_inf for d in DOCS])
print(f"  TRAM-TEST ({int(test.sum())} frases, {len(set(np.array(DOCS)[test]))} informes; los otros informes se usaron para ENTRENAR este modelo):")
print(f"     top-10 {ic_cluster(t10[test], docs[test])} (informes) | {ic_cluster(t10[test], tec_[test])} (tecnicas)")
print(f"     top-1  {ic_cluster(t1[test], docs[test])} (informes) | {ic_cluster(t1[test], tec_[test])} (tecnicas)")
