#!/usr/bin/env python3
"""E41 (revision honesta de CSLS y IC por documento): examen EXTERNO y HUMANO: TRAM2 (CTID/MITRE, Apache-2.0): frases de informes CTI reales etiquetadas por expertos (single_label.json). Solo 50 tecnicas, ingles, tercera persona.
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
import glob
sys.path.insert(0, str(R / "colab")); from modal_lora import app, embeber
nombre = "q-4b-enr"; D = np.load(R / f"data/ft/{nombre}/E_enr.npy")
POOL = [x for f in sorted(glob.glob(str(R / "tests/espanol/entrenamiento/lote_*.json"))) for x in json.load(open(f))]
with app.run():
    Qp = np.array(embeber.remote(nombre, [x["consulta"] for x in POOL], INS), dtype=np.float32)
    Qt = np.concatenate([np.array(embeber.remote(nombre, T[i:i + 1000], INS), dtype=np.float32) for i in range(0, len(T), 1000)])
np.save(R / f"data/ft/{nombre}/Q_pool.npy", Qp); np.save(R / f"data/ft/{nombre}/Q_tram.npy", Qt)
Qex = np.load(R / f"data/ft/{nombre}/Q_examen.npy"); OP = json.loads((R / "tests/espanol/consultas_operador.json").read_text()); AL = json.loads((R / "tests/espanol/alertas_deepseek.json").read_text())
pool_lab = np.array([ix[x["tecnica"]] for x in POOL]); entren = np.zeros(len(ents), bool); entren[list(set(pool_lab))] = True
print(f"pool: {len(POOL)} consultas de {entren.sum()} tecnicas entrenadas; las otras {(~entren).sum()} (incluye las {len(set(l for l in [a['tecnica'] for a in OP+AL]))} del examen) NO tienen consultas en el pool\n")
def hits(S, labs):
    o = np.argsort(-S, axis=1)[:, :10]; li = np.array([ix[l] for l in labs]); return (o[:, 0] == li).astype(float), (o == li[:, None]).any(1).astype(float)
def rd(k, excl_propio):
    S = D @ Qp.T                                                        # (706 docs, pool)
    if excl_propio: S = np.where(pool_lab[None, :] == np.arange(len(ents))[:, None], -9.0, S)   # ignora las consultas cuya etiqueta es el propio doc
    return np.sort(S, axis=1)[:, -k:].mean(axis=1)
conj = {"OPERADOR": (Qex[:120], [a["tecnica"] for a in OP]), "ALERTAS": (Qex[120:], [a["tecnica"] for a in AL])}
print(f"{'variante':<62}| {'OPERADOR top-10 / top-1':<26}| ALERTAS top-10 / top-1")
def fila(nom, fn):
    out = []
    for q, labs in conj.values():
        t1, t10 = hits(fn(q), labs); out.append(f"{t10.mean()*100:5.1f}% / {t1.mean()*100:5.1f}%")
    print(f"{nom:<62}| {out[0]:<26}| {out[1]}", flush=True)
fila("sin correccion", lambda q: q @ D.T)
fila("CSLS k=5 a=0.75 con el pool tal cual (lo que publique en E34-E36)", lambda q: q @ D.T - 0.75 * rd(5, False)[None])
fila("CSLS k=5 a=0.75 EXCLUYENDO las consultas propias de cada doc", lambda q: q @ D.T - 0.75 * rd(5, True)[None])
fila("CONTROL: penalizacion constante 0.05 a las tecnicas entrenadas", lambda q: q @ D.T - 0.05 * entren[None])
# TRAM: base y CSLS honesto, con IC por bootstrap de DOCUMENTOS (informes) y por tecnica
S0 = Qt @ D.T; S1 = Qt @ D.T - 0.75 * rd(5, True)[None]
docs = np.array(DOCS); tec_ = np.array(L)
def ic_cluster(v, grupos, B=2000, rng=np.random.default_rng(7)):
    u = np.unique(grupos); idx = {g: np.where(grupos == g)[0] for g in u}; m = []
    for _ in range(B):
        g = rng.choice(u, len(u)); m.append(np.concatenate([v[idx[x]] for x in g]).mean())
    return f"{v.mean()*100:5.1f}% [{np.percentile(m, 2.5)*100:4.1f}-{np.percentile(m, 97.5)*100:4.1f}]"
print(f"\nTRAM (4B, {len(T)} frases, {len(set(DOCS))} informes, {len(set(L))} tecnicas) top-10 / top-1, IC 95 % por bootstrap de INFORMES y de TECNICAS:")
for nom, S in (("sin correccion", S0), ("CSLS honesto (excluye propias)", S1)):
    t1, t10 = hits(S, L); print(f"  {nom:<32} top-10 {ic_cluster(t10, docs)} (informes) {ic_cluster(t10, tec_)} (tecnicas) | top-1 {ic_cluster(t1, docs)} (informes)", flush=True)
