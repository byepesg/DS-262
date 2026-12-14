#!/usr/bin/env python3
"""E8: reranking con LLM sobre los candidatos de la fusion. Solo A y B. Uso: .venv/bin/python -I vector/lab_local3.py [N_candidatos]"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from lab_local import BASE, CONJ, TUNED, cargar_modelo, construir, emb_docs, lista_densa, puesto, rrf, tec  # noqa: E402
from lab_local2 import puesto_fam, resumen  # noqa: E402
from reescribir import reescribir  # noqa: E402
from rerank import rerank  # noqa: E402

N = int(sys.argv[1]) if len(sys.argv) > 1 else 12
desc = {}
for c in tec:
    if c["n_fragmento"] == 0:
        t = c["texto"].split(". ", 1)
        desc[c["entity_id"]] = f"{c['nombre']}: {t[1].split('. ')[0] if len(t) > 1 else ''}"


def main():
    modelo = cargar_modelo(TUNED); D = emb_docs(None, BASE, "passage: "); sp = construir(expandir_proc=400, expandir_det=150)
    res = {}
    for s, casos in CONJ.items():
        rw = [reescribir(c["consulta"]) if len(c["consulta"].split()) > 1 else c["consulta"] for c in casos]
        Q0 = modelo.encode(["query: " + c["consulta"] for c in casos], normalize_embeddings=True, show_progress_bar=False)
        Q1 = modelo.encode(["query: " + r for r in rw], normalize_embeddings=True, show_progress_bar=False)
        filas = []
        for i, (a, b, c, r) in enumerate(zip(Q0, Q1, casos, rw), 1):
            f4 = rrf([lista_densa(a, D, 40), sp(c["consulta"], 40), lista_densa(b, D, 40), sp(r, 40)], k=20, top=40)
            cand = f4[:N]
            rr = rerank(c["consulta"], [(e, desc[e]) for e in cand]) + f4[N:]
            filas.append((f4, rr, c["esperado"]))
            print(f"  {s} {i}/{len(casos)}", end="\r", flush=True)
        res[s] = filas
    print(" " * 30)
    print(f"candidatos al reranker: {N}\nformato: top1/n  top3  top10  MRR\n")
    print(f"{'':<26}| A exacto           | B exacto           | B por FAMILIA")
    for nombre, idx in (("fusion 4 listas (sin rerank)", 0), (f"+ rerank LLM sobre top-{N}", 1)):
        fila = f"{nombre:<26}"
        fila += f"| {resumen([puesto(x[idx], x[2]) for x in res['A']]):<19}"
        fila += f"| {resumen([puesto(x[idx], x[2]) for x in res['B']]):<19}"
        fila += f"| {resumen([puesto_fam(x[idx], x[2]) for x in res['B']])}"
        print(fila)


if __name__ == "__main__":
    main()
