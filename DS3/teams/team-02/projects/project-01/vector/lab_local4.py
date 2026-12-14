#!/usr/bin/env python3
"""E9: reranker LOCAL (cross-encoder bge-reranker-v2-m3, GPU, sin cuota) sobre los candidatos del modelo afinado v2 + disperso V6.
Candidatos: fusion directa (k=20) o fusion de 4 listas (con reescritura cacheada). Solo A y B. Uso: .venv/bin/python -I vector/lab_local4.py"""
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).parent))
from lab_local import BASE, CONJ, TUNED, cargar_modelo, construir, emb_docs, lista_densa, puesto, rrf, tec  # noqa: E402
from lab_local2 import puesto_fam, resumen  # noqa: E402
from reescribir import reescribir  # noqa: E402
from sentence_transformers import CrossEncoder  # noqa: E402

doc = {}
for c in tec:
    if c["n_fragmento"] == 0:
        doc[c["entity_id"]] = " ".join(c["texto"].split()[:150])


def main(N=12):
    modelo = cargar_modelo(TUNED); D = emb_docs(None, BASE, "passage: "); sp = construir(expandir_proc=400, expandir_det=150)
    ce = CrossEncoder("BAAI/bge-reranker-v2-m3", device="cuda", max_length=320, model_kwargs={"dtype": torch.float16})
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
            out = {"fusion directa": f2[:10], "fusion 4 listas": f4[:10]}
            for nombre, f in (("directa", f2), ("4 listas", f4)):
                cand = f[:N]
                sc = ce.predict([(c["consulta"], doc[e]) for e in cand], batch_size=8, show_progress_bar=False)
                orden = [e for _, e in sorted(zip(sc, cand), key=lambda x: -x[0])]
                out[f"{nombre} + CE solo"] = orden + f[N:]
                out[f"{nombre} + CE fusionado"] = rrf([orden, f[:N]], k=20, top=40)   # reranker + orden original
            filas.append((out, c["esperado"]))
        res[s] = filas
    print(f"candidatos al reranker: {N} | formato: top1/n  top3  top10  MRR\n")
    print(f"{'':<30}| A exacto           | B exacto           | B por FAMILIA")
    for k in res["A"][0][0]:
        fila = f"{k:<30}"
        fila += f"| {resumen([puesto(x[0][k], x[1]) for x in res['A']]):<19}"
        fila += f"| {resumen([puesto(x[0][k], x[1]) for x in res['B']]):<19}"
        fila += f"| {resumen([puesto_fam(x[0][k], x[1]) for x in res['B']])}"
        print(fila)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 12)
