#!/usr/bin/env python3
"""Evalua un reranker con adaptador LoRA (o el base si no se da adaptador) sobre A y B, con las mismas listas de candidatos que lab_local4.
Uso: .venv/bin/python -I colab/eval_reranker.py [carpeta_adaptador]   (C NO se toca)"""
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).parent.parent / "vector"))
from lab_local import BASE, CONJ, TUNED, cargar_modelo, construir, emb_docs, lista_densa, puesto, rrf, tec  # noqa: E402
from lab_local2 import puesto_fam, resumen  # noqa: E402
from reescribir import reescribir  # noqa: E402
from transformers import AutoModelForSequenceClassification, AutoTokenizer  # noqa: E402

N = 12
doc = {}
for c in tec:
    if c["n_fragmento"] == 0:
        doc[c["entity_id"]] = " ".join(c["texto"].split()[:150])
tok = AutoTokenizer.from_pretrained("BAAI/bge-reranker-v2-m3")
ce = AutoModelForSequenceClassification.from_pretrained("BAAI/bge-reranker-v2-m3", dtype=torch.float16).to("cuda")
if len(sys.argv) > 1:
    from peft import PeftModel
    ce = PeftModel.from_pretrained(ce, sys.argv[1]).to("cuda")
ce.eval()


@torch.no_grad()
def puntos(q, cand):
    enc = tok([q] * len(cand), [doc[e] for e in cand], padding=True, truncation="only_second", max_length=256, return_tensors="pt").to("cuda")
    return ce(**enc).logits.float().view(-1).tolist()


modelo = cargar_modelo(TUNED); D = emb_docs(None, BASE, "passage: "); sp = construir(expandir_proc=400, expandir_det=150)
res = {}
for s, casos in CONJ.items():
    rw = [reescribir(c["consulta"]) if len(c["consulta"].split()) > 1 else c["consulta"] for c in casos]
    Q0 = modelo.encode(["query: " + c["consulta"] for c in casos], normalize_embeddings=True, show_progress_bar=False)
    Q1 = modelo.encode(["query: " + r for r in rw], normalize_embeddings=True, show_progress_bar=False)
    filas = []
    for a, b, c, r in zip(Q0, Q1, casos, rw):
        d0, s0 = lista_densa(a, D, 40), sp(c["consulta"], 40)
        f2 = rrf([d0, s0], k=20, top=40)
        f4 = rrf([d0, s0, lista_densa(b, D, 40), sp(r, 40)], k=20, top=40)
        out = {"fusion directa (sin reranker)": f2[:10], "fusion 4 listas (sin reranker)": f4[:10]}
        for nombre, f in (("directa", f2), ("4 listas", f4)):
            cand = f[:N]
            orden = [e for _, e in sorted(zip(puntos(c["consulta"], cand), cand), key=lambda x: -x[0])]
            out[f"{nombre} + reranker solo"] = orden + f[N:]
            out[f"{nombre} + reranker fusionado"] = rrf([orden, f[:N]], k=20, top=40)
        filas.append((out, c["esperado"]))
    res[s] = filas
print(f"reranker: {'adaptador ' + sys.argv[1] if len(sys.argv) > 1 else 'base sin afinar'} | formato: top1/n top3 top10 MRR\n")
print(f"{'':<34}| A exacto           | B exacto           | B por FAMILIA")
for k in res["A"][0][0]:
    print(f"{k:<34}| {resumen([puesto(x[0][k], x[1]) for x in res['A']]):<19}| {resumen([puesto(x[0][k], x[1]) for x in res['B']]):<19}| {resumen([puesto_fam(x[0][k], x[1]) for x in res['B']])}")
