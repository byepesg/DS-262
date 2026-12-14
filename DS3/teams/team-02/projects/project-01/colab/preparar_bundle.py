#!/usr/bin/env python3
"""Arma el paquete para entrenar el reranker en Colab: grupos (alerta, 1 tecnica correcta, 7 negativas SEMI-dificiles) + textos de las tecnicas.
Negativas: puestos 3-20 del ranking del modelo base (no los 1-2 primeros: con etiquetas discutibles, los mas parecidos suelen ser
respuestas validas y entrenarlos como "incorrectos" mete ruido), sin la familia de la correcta. NO incluye casos de evaluacion ni C.
Uso: .venv/bin/python -I colab/preparar_bundle.py"""
import json, random
from pathlib import Path
import numpy as np
import torch
from sentence_transformers import SentenceTransformer

RAIZ = Path(__file__).parent.parent
rnd = random.Random(7)
BASE = "intfloat/multilingual-e5-base"
chunks = [json.loads(l) for l in (RAIZ / "data" / "chunks_attack.jsonl").read_text().splitlines()]
tec = [c for c in chunks if c["tipo"] == "Technique"]
D = np.load(RAIZ / "data" / "emb_local" / (BASE.replace("/", "__") + "_docs.npy"))
primero = {}
for i, c in enumerate(tec):
    primero.setdefault(c["entity_id"], i)
ents = list(primero)
E = D[[primero[e] for e in ents]]
docs = {e: " ".join(tec[primero[e]]["texto"].split()[:150]) for e in ents}
filas = [json.loads(l) for l in (RAIZ / "data" / "ft" / "train.jsonl").read_text().splitlines()]    # datos v2: Sigma (sin A/B/C) + ATT&CK
m = SentenceTransformer(BASE, device="cuda" if torch.cuda.is_available() else "cpu")
Q = m.encode(["query: " + r["anchor"] for r in filas], batch_size=128, normalize_embeddings=True, show_progress_bar=False)
S = Q @ E.T
fam = lambda e: e.split(".")[0]
grupos = []
for r, s in zip(filas, S):
    orden = [ents[j] for j in np.argsort(-s)[:40] if fam(ents[j]) != fam(r["tecnica"])]
    cand = orden[2:20]
    if len(cand) >= 7:
        grupos.append({"q": r["anchor"], "pos": r["tecnica"], "negs": rnd.sample(cand, 7)})
out = RAIZ / "colab" / "bundle"
(out / "docs.json").write_text(json.dumps(docs, ensure_ascii=False))
with (out / "train_rerank.jsonl").open("w") as f:
    for g in grupos:
        f.write(json.dumps(g, ensure_ascii=False) + "\n")
print(f"grupos: {len(grupos)} | tecnicas: {len(docs)} | tamano: {sum(p.stat().st_size for p in out.iterdir()) / 1e6:.1f} MB")
