#!/usr/bin/env python3
"""E38: evaluador Qwen3-Reranker-4B ZERO-SHOT sobre el top-10 del buscador 4B LoRA (docs enriquecidos). Examenes: operador y alertas (120 c/u). Sin Gemini; C no se toca."""
import json, sys
from pathlib import Path
import numpy as np
R = Path(__file__).parent.parent; sys.path.insert(0, str(R / "colab"))
from modal_reranker import app, puntuar
OP = json.loads((R / "tests/espanol/consultas_operador.json").read_text()); AL = json.loads((R / "tests/espanol/alertas_deepseek.json").read_text())
ents = json.load(open(R / "colab/bundle_q/ents.json")); D = np.load(R / "data/ft/q-4b-enr/E_enr.npy"); Q = np.load(R / "data/ft/q-4b-enr/Q_examen.npy")
docs = json.load(open(R / "colab/bundle_q/docs_enr.json")); N = 10
cortar = lambda t, n=170: " ".join(t.split()[:n])  # noqa: E731
conj = {"OPERADOR": (Q[:120], OP, "consulta"), "ALERTAS": (Q[120:], AL, "alerta")}
for nom, (q, items, campo) in conj.items():
    top = np.argsort(-(q @ D.T), axis=1)[:, :N]; pares = [[it[campo], cortar(docs[ents[j]])] for it, row in zip(items, top) for j in row]
    with app.run(): sc = np.array(puntuar.remote(pares)).reshape(len(items), N)
    pos0, pos1 = [], []
    for it, row, s in zip(items, top, sc):
        lab = it["tecnica"]; c = [ents[j] for j in row]; pos0.append(c.index(lab) + 1 if lab in c else None)
        o = [c[k] for k in np.argsort(-s)]; pos1.append(o.index(lab) + 1 if lab in o else None)
    f = lambda p, k: sum(1 for x in p if x and x <= k) / len(p) * 100  # noqa: E731
    mrr = lambda p: sum(1 / x for x in p if x) / len(p)  # noqa: E731
    print(f"{nom}: top-1 buscador {f(pos0,1):.1f}% -> con evaluador {f(pos1,1):.1f}% | top-3 {f(pos0,3):.1f}% -> {f(pos1,3):.1f}% | MRR {mrr(pos0):.3f} -> {mrr(pos1):.3f} | (techo: la correcta esta en el top-10 en {f(pos0,10):.1f}%)", flush=True)
