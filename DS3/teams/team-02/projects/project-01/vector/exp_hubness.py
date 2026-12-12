#!/usr/bin/env python3
"""E34: correccion de hubness (CSLS) sin reentrenar, sobre el modelo final op10 ep3. Pool de sesgo = consultas de entrenamiento de operador (sin etiquetas de examen).
Protocolo honesto: los parametros (k, a) se eligen en UN examen y se miden en el OTRO (alertas -> operador y operador -> alertas). C NO se toca.
Metricas: top-10 exacto, top-10 con padre<->hijo equivalentes, top-10 por familia, y MRR exacto."""
import glob, json, sys
from pathlib import Path
import numpy as np, torch
sys.path.insert(0, str(Path(__file__).parent))
R = Path(__file__).parent.parent
from local_eval import tec
from sentence_transformers import SentenceTransformer
OP = json.loads((R / "tests/espanol/consultas_operador.json").read_text()); AL = json.loads((R / "tests/espanol/alertas_deepseek.json").read_text())
POOL = [x["consulta"] for f in sorted(glob.glob(str(R / "tests/espanol/entrenamiento/lote_*.json"))) for x in json.load(open(f))]
INS = "Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
DQ = np.load(R / "data/emb_local/Qwen__Qwen3-Embedding-0.6B_docs.npy")
ent = [c["entity_id"] for c in tec]; ents = sorted(set(ent)); ix = {e: i for i, e in enumerate(ents)}; row_ent = np.array([ix[e] for e in ent])
m = SentenceTransformer("data/ft/q-qwen3-op10/ep3", device="cuda", model_kwargs={"torch_dtype": torch.float16}); m.max_seq_length = 160
enc = lambda T: m.encode([INS + t for t in T], batch_size=8, normalize_embeddings=True, show_progress_bar=False).astype(np.float32)  # noqa: E731
Qop, Qal, Qpool = enc([a["consulta"] for a in OP]), enc([a["alerta"] for a in AL]), enc(POOL)
fam = lambda e: e.split(".")[0]  # noqa: E731
def aceptables(label):
    s = {label, fam(label)} | {e for e in ents if e.startswith(label + ".")}
    return {e for e in s if e in ix}
def rank_entities(Q, a, rd):
    S = Q @ DQ.T - a * rd[None, :]                       # (n, chunks)
    E = np.full((Q.shape[0], len(ents)), -1e9, dtype=np.float32)
    for j in range(S.shape[1]): E[:, row_ent[j]] = np.maximum(E[:, row_ent[j]], S[:, j])
    return np.argsort(-E, axis=1)
def metr(order, labels):
    out = {"ex10": 0, "pc10": 0, "fa10": 0, "ex1": 0}; rr = 0.0
    for o, lab in zip(order, labels):
        top = [ents[i] for i in o[:10]]
        if lab in top: out["ex10"] += 1
        if top and top[0] == lab: out["ex1"] += 1
        if any(t in aceptables(lab) for t in top): out["pc10"] += 1
        if any(fam(t) == fam(lab) for t in top): out["fa10"] += 1
        p = [i + 1 for i, e in enumerate([ents[i] for i in o[:10]]) if e == lab]; rr += 1 / p[0] if p else 0
    n = len(labels); return {**{k: v / n for k, v in out.items()}, "mrr": rr / n}
def rd_vec(k):
    S = DQ @ Qpool.T; return np.sort(S, axis=1)[:, -k:].mean(axis=1)
LO, LA = [a["tecnica"] for a in OP], [a["tecnica"] for a in AL]
grid = [(k, a) for k in (5, 10, 20, 50) for a in (0.0, 0.25, 0.5, 0.75, 1.0)]
res = {}
for (k, a) in grid:
    rd = rd_vec(k); res[(k, a)] = (metr(rank_entities(Qop, a, rd), LO), metr(rank_entities(Qal, a, rd), LA))
def fila(mm): return f"top10 exacto {mm['ex10']*100:5.1f}% | padre/hijo {mm['pc10']*100:5.1f}% | familia {mm['fa10']*100:5.1f}% | top1 {mm['ex1']*100:4.1f}% | MRR {mm['mrr']:.3f}"
print("SIN correccion  | operador:", fila(res[(5, 0.0)][0])); print("                | alertas :", fila(res[(5, 0.0)][1]))
# eleccion cruzada: criterio = top-10 exacto + MRR (promedio) en el OTRO examen
best_al = max(grid, key=lambda g: res[g][1]["ex10"] + res[g][1]["mrr"]); best_op = max(grid, key=lambda g: res[g][0]["ex10"] + res[g][0]["mrr"])
print(f"\nELEGIDO EN ALERTAS (k={best_al[0]}, a={best_al[1]}) -> MEDIDO EN OPERADOR:", fila(res[best_al][0]))
print(f"ELEGIDO EN OPERADOR (k={best_op[0]}, a={best_op[1]}) -> MEDIDO EN ALERTAS:", fila(res[best_op][1]))
print("\nmalla completa (operador | alertas), top-10 exacto:")
for g in grid: print(f"  k={g[0]:>2} a={g[1]:<4}| {res[g][0]['ex10']*100:5.1f}% MRR {res[g][0]['mrr']:.3f} | {res[g][1]['ex10']*100:5.1f}% MRR {res[g][1]['mrr']:.3f}")
