#!/usr/bin/env python3
"""E37: examen EXTERNO y HUMANO: TRAM2 (CTID/MITRE, Apache-2.0): frases de informes CTI reales etiquetadas por expertos (single_label.json). Solo 50 tecnicas, ingles, tercera persona.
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
for x in sl:
    t = norm(x["text"])
    if t in vistos: continue
    vistos.add(t)
    if x["label"] not in ix: sin_id += 1; continue
    g = ngr(x["text"])
    if g and len(g & G) / len(g) >= 0.5: fuga += 1; continue
    filas.append((x["text"], x["label"]))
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
D0 = np.load(R / "data/emb_local/Qwen__Qwen3-Embedding-0.6B_docs.npy"); ent0 = np.array([ix[c["entity_id"]] for c in tec])
def a_entidades(S):
    E = np.full((S.shape[0], len(ents)), -1e9, dtype=np.float32)
    for j in range(S.shape[1]): E[:, ent0[j]] = np.maximum(E[:, ent0[j]], S[:, j])
    return E
E_enr = np.load(R / "data/ft/q-qwen3-enr/E_enr.npy"); r50 = {ix[l] for l in set(L)}
print(f"\n{'modelo':<44}| {'top-1 [IC95]':<19}| {'top-3 [IC95]':<19}| {'top-10 [IC95]':<19}| padre/hijo top-10", flush=True)
for nom, ruta, tipo in (("Qwen3 ep1 (antes de entrenar con operador)", "data/ft/q-qwen3/ep1", "viejo"), ("op10 ep3 (docs oficiales)", "data/ft/q-qwen3-op10/ep3", "viejo"), ("enr ep3 (docs enriquecidos)", "data/ft/q-qwen3-enr/ep3", "enr")):
    m = SentenceTransformer(ruta, device="cuda", model_kwargs={"torch_dtype": torch.float16}); m.max_seq_length = 160
    Q = m.encode([INS + t for t in T], batch_size=16, normalize_embeddings=True, show_progress_bar=False).astype(np.float32); del m; torch.cuda.empty_cache()
    S = a_entidades(Q @ D0.T) if tipo == "viejo" else Q @ E_enr.T
    for rotulo, rs in (("706 candidatos", None), ("solo las 50 de TRAM", r50)):
        r1, r3, r10, pc, mrr = metricas(S, rs)
        print(f"{nom + ' | ' + rotulo:<44}| {ic(r1):<19}| {ic(r3):<19}| {ic(r10):<19}| {pc.mean()*100:5.1f}%  MRR {mrr.mean():.3f}", flush=True)
