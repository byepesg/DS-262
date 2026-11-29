#!/usr/bin/env python3
"""Puntos de control (epocas) del 4B: SELECCION en la mitad de los informes de TRAM (dev) y REPORTE en la otra mitad (test) + sinteticos: examen EXTERNO y HUMANO: TRAM2 (CTID/MITRE, Apache-2.0): frases de informes CTI reales etiquetadas por expertos (single_label.json). Solo 50 tecnicas, ingles, tercera persona.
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
sys.path.insert(0, str(R / "colab")); from modal_lora import app, embeber_adaptador
D = np.load(R / "data/ft/q-4b-enr/E_enr.npy")
OP = json.loads((R / "tests/espanol/consultas_operador.json").read_text()); AL = json.loads((R / "tests/espanol/alertas_deepseek.json").read_text())
docs = np.array(DOCS); rng = np.random.default_rng(11); inf = np.array(sorted(set(DOCS))); rng.shuffle(inf); dev_inf = set(inf[: len(inf) // 2]); es_dev = np.array([d in dev_inf for d in docs])
print(f"TRAM: {es_dev.sum()} frases en DEV ({len(dev_inf)} informes, para elegir) | {(~es_dev).sum()} en TEST ({len(inf)-len(dev_inf)} informes, para reportar)", flush=True)
def hits(S, labs):
    o = np.argsort(-S, axis=1)[:, :10]; li = np.array([ix[l] for l in labs]); return (o[:, 0] == li).astype(float), (o == li[:, None]).any(1).astype(float)
textos = T + [a["consulta"] for a in OP] + [a["alerta"] for a in AL]; nT = len(T)
print(f"{'checkpoint':<26}| {'TRAM-DEV top-10/top-1':<24}| {'TRAM-TEST top-10/top-1':<24}| {'OPERADOR t10/t1':<17}| ALERTAS t10/t1", flush=True)
for salida, ep in (("q-4b-enr", 1), ("q-4b-enr", 2), ("q-4b-fuerte", 1), ("q-4b-fuerte", 2), ("q-4b-fuerte", 3)):
    with app.run(): Q = np.array(embeber_adaptador.remote(salida, ep, textos, INS, "Qwen/Qwen3-Embedding-4B"), dtype=np.float32)
    t1, t10 = hits(Q[:nT] @ D.T, L); o1, o10 = hits(Q[nT:nT + 120] @ D.T, [a["tecnica"] for a in OP]); a1, a10 = hits(Q[nT + 120:] @ D.T, [a["tecnica"] for a in AL])
    f = lambda a, b: f"{a*100:5.1f}% / {b*100:5.1f}%"  # noqa: E731
    print(f"{salida + ' ep' + str(ep):<26}| {f(t10[es_dev].mean(), t1[es_dev].mean()):<24}| {f(t10[~es_dev].mean(), t1[~es_dev].mean()):<24}| {f(o10.mean(), o1.mean()):<17}| {f(a10.mean(), a1.mean())}", flush=True)
