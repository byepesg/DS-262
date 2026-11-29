#!/usr/bin/env python3
"""E36: evalua el modelo de consulta LoRA grande (Modal, funcion `embeber`) contra sus documentos enriquecidos (E_enr.npy). Mismas metricas y protocolo CSLS cruzado que E34/E35.
Uso: MODELO=Qwen/Qwen3-Embedding-4B .venv/bin/python -I vector/exp_lora.py q-4b-enr   (C NO se toca)"""
import glob, json, sys
from pathlib import Path
import numpy as np
R = Path(__file__).parent.parent; sys.path.insert(0, str(R / "colab"))
from modal_lora import app, embeber
nombre = sys.argv[1] if len(sys.argv) > 1 else "q-4b-enr"
OP = json.loads((R / "tests/espanol/consultas_operador.json").read_text()); AL = json.loads((R / "tests/espanol/alertas_deepseek.json").read_text())
POOL = [x["consulta"] for f in sorted(glob.glob(str(R / "tests/espanol/entrenamiento/lote_*.json"))) for x in json.load(open(f))]
INS = "Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
ents = json.load(open(R / "colab/bundle_q/ents.json")); D = np.load(R / f"data/ft/{nombre}/E_enr.npy")
with app.run():
    Qo = np.array(embeber.remote(nombre, [a["consulta"] for a in OP], INS), dtype=np.float32)
    Qa = np.array(embeber.remote(nombre, [a["alerta"] for a in AL], INS), dtype=np.float32)
    Qp = np.array(embeber.remote(nombre, POOL, INS), dtype=np.float32)
np.save(R / f"data/ft/{nombre}/Q_examen.npy", np.concatenate([Qo, Qa]))
fam = lambda e: e.split(".")[0]  # noqa: E731
acep = lambda lab: {lab, fam(lab)} | {e for e in ents if e.startswith(lab + ".")}  # noqa: E731
def metr(S, labels):
    o = np.argsort(-S, axis=1); n = len(labels); r = {"ex10": 0, "pc10": 0, "fa10": 0, "ex1": 0, "mrr": 0.0}
    for oo, lab in zip(o, labels):
        top = [ents[i] for i in oo[:10]]
        r["ex10"] += lab in top; r["ex1"] += top[0] == lab; r["pc10"] += any(t in acep(lab) for t in top); r["fa10"] += any(fam(t) == fam(lab) for t in top)
        r["mrr"] += next((1 / (i + 1) for i, t in enumerate(top) if t == lab), 0)
    return {k: v / n for k, v in r.items()}
def fila(m): return f"top10 exacto {m['ex10']*100:5.1f}% | padre/hijo {m['pc10']*100:5.1f}% | familia {m['fa10']*100:5.1f}% | top1 {m['ex1']*100:4.1f}% | MRR {m['mrr']:.3f}"
LO, LA = [a["tecnica"] for a in OP], [a["tecnica"] for a in AL]
rdv = lambda k: np.sort(D @ Qp.T, axis=1)[:, -k:].mean(axis=1)  # noqa: E731
grid = [(k, a) for k in (5, 10, 20) for a in (0.0, 0.25, 0.5, 0.75, 1.0)]
res = {g: (metr(Qo @ D.T - g[1] * rdv(g[0])[None], LO), metr(Qa @ D.T - g[1] * rdv(g[0])[None], LA)) for g in grid}
b_al = max(grid, key=lambda g: res[g][1]["ex10"] + res[g][1]["mrr"]); b_op = max(grid, key=lambda g: res[g][0]["ex10"] + res[g][0]["mrr"])
print(f"=== {nombre} (dim {D.shape[1]})")
print("  sin correccion | operador:", fila(res[(5, 0.0)][0])); print("                 | alertas :", fila(res[(5, 0.0)][1]))
print(f"  CSLS (k={b_al[0]}, a={b_al[1]}, elegido en ALERTAS) -> OPERADOR:", fila(res[b_al][0]))
print(f"  CSLS (k={b_op[0]}, a={b_op[1]}, elegido en OPERADOR) -> ALERTAS:", fila(res[b_op][1]))
