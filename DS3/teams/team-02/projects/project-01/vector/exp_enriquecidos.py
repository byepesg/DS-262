#!/usr/bin/env python3
"""E35: lado documento ENRIQUECIDO (nombre + descripcion + tacticas + plataformas + procedimientos + deteccion) + consulta entrenada contra esos vectores (op10 datos, receta igual).
Comparacion con el modelo actual (documentos = descripcion oficial). Con y sin correccion de hubness (CSLS), parametros elegidos en un examen y medidos en el otro. C NO se toca."""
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
ents = json.load(open(R / "colab/bundle_q/ents.json")); ix = {e: i for i, e in enumerate(ents)}
D0 = np.load(R / "data/emb_local/Qwen__Qwen3-Embedding-0.6B_docs.npy"); ent0 = [c["entity_id"] for c in tec]
fam = lambda e: e.split(".")[0]  # noqa: E731
acep = lambda lab: {lab, fam(lab)} | {e for e in ents if e.startswith(lab + ".")}  # noqa: E731
def puntajes(Q, D, rows, a, rd):
    S = Q @ D.T - a * rd[None, :]
    if rows is None: return S
    E = np.full((Q.shape[0], len(ents)), -1e9, dtype=np.float32)
    for j in range(S.shape[1]): E[:, rows[j]] = np.maximum(E[:, rows[j]], S[:, j])
    return E
def metr(E, labels):
    o = np.argsort(-E, axis=1); n = len(labels); r = {"ex10": 0, "pc10": 0, "fa10": 0, "ex1": 0, "mrr": 0.0}
    for oo, lab in zip(o, labels):
        top = [ents[i] for i in oo[:10]]
        r["ex10"] += lab in top; r["ex1"] += top[0] == lab; r["pc10"] += any(t in acep(lab) for t in top); r["fa10"] += any(fam(t) == fam(lab) for t in top)
        r["mrr"] += next((1 / (i + 1) for i, t in enumerate(top) if t == lab), 0)
    return {k: v / n for k, v in r.items()}
def fila(m): return f"top10 exacto {m['ex10']*100:5.1f}% | padre/hijo {m['pc10']*100:5.1f}% | familia {m['fa10']*100:5.1f}% | top1 {m['ex1']*100:4.1f}% | MRR {m['mrr']:.3f}"
LO, LA = [a["tecnica"] for a in OP], [a["tecnica"] for a in AL]
def evaluar(nombre, ruta_modelo, D, rows):
    m = SentenceTransformer(ruta_modelo, device="cuda", model_kwargs={"torch_dtype": torch.float16}); m.max_seq_length = 160
    enc = lambda T: m.encode([INS + t for t in T], batch_size=8, normalize_embeddings=True, show_progress_bar=False).astype(np.float32)  # noqa: E731
    Qo, Qa, Qp = enc([a["consulta"] for a in OP]), enc([a["alerta"] for a in AL]), enc(POOL); del m; torch.cuda.empty_cache()
    rdv = lambda k: np.sort(D @ Qp.T, axis=1)[:, -k:].mean(axis=1)  # noqa: E731
    grid = [(k, a) for k in (5, 10, 20) for a in (0.0, 0.25, 0.5, 0.75, 1.0)]
    res = {g: (metr(puntajes(Qo, D, rows, g[1], rdv(g[0])), LO), metr(puntajes(Qa, D, rows, g[1], rdv(g[0])), LA)) for g in grid}
    b_al = max(grid, key=lambda g: res[g][1]["ex10"] + res[g][1]["mrr"]); b_op = max(grid, key=lambda g: res[g][0]["ex10"] + res[g][0]["mrr"])
    print(f"\n=== {nombre}")
    print("  sin correccion | operador:", fila(res[(5, 0.0)][0])); print("                 | alertas :", fila(res[(5, 0.0)][1]))
    print(f"  CSLS (k={b_al[0]}, a={b_al[1]}, elegido en ALERTAS) -> OPERADOR:", fila(res[b_al][0]))
    print(f"  CSLS (k={b_op[0]}, a={b_op[1]}, elegido en OPERADOR) -> ALERTAS:", fila(res[b_op][1]), flush=True)
evaluar("ACTUAL: documentos = descripcion oficial, consulta op10", "data/ft/q-qwen3-op10/ep3", D0, np.array([ix[e] for e in ent0]))
E_enr = np.load(R / "data/ft/q-qwen3-enr/E_enr.npy")
for ep in (1, 3): evaluar(f"ENRIQUECIDO: documentos enriquecidos + consulta entrenada contra ellos (ep{ep})", f"data/ft/q-qwen3-enr/ep{ep}", E_enr, None)
