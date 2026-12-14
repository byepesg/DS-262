#!/usr/bin/env python3
"""Paso B: mide el pipeline sobre B con etiqueta CRUDA (Sigma) vs AUDITADA (tests/auditoria_B.json, congelado antes de medir) vs AUDITADA sin ambiguos. Solo B; C no se toca."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from exp_sparse import construir
from fusion import rrf
from lab_local import BASE, TUNED, cargar_modelo, emb_docs, lista_densa
from local_eval import CONJ
from reescribir import reescribir
R = Path(__file__).parent.parent
AUD = json.loads((R / "tests/auditoria_B.json").read_text())
B = CONJ["B"]
m = cargar_modelo(TUNED); D = emb_docs(None, BASE, "passage: "); sp = construir(expandir_proc=400, expandir_det=150)
rw = [reescribir(c["consulta"]) if len(c["consulta"].split()) > 1 else c["consulta"] for c in B]
Q0 = m.encode(["query: " + c["consulta"] for c in B], normalize_embeddings=True, show_progress_bar=False)
Q1 = m.encode(["query: " + r for r in rw], normalize_embeddings=True, show_progress_bar=False)
def pos(lista, buenas):
    p = [i + 1 for i, e in enumerate(lista[:10]) if e in buenas]
    return min(p) if p else None
def res(ps):
    n = len(ps); return f"{sum(p == 1 for p in ps):>2}/{n:<2} {sum(bool(p) and p <= 3 for p in ps):>2} {sum(bool(p) for p in ps):>2}  MRR {sum(1 / p for p in ps if p) / n:.3f}"
listas = {"fusion directa": [], "4 listas": []}
for i, c in enumerate(B):
    d0, s0 = lista_densa(Q0[i], D, 40), sp(c["consulta"], 40)
    listas["fusion directa"].append(rrf([d0, s0], k=20, top=40))
    listas["4 listas"].append(rrf([d0, s0, lista_densa(Q1[i], D, 40), sp(rw[i], 40)], k=20, top=40))
print("top1/n top3 top10 MRR\n")
print(f"{'pipeline':<16}| {'CRUDA (Sigma)':<26}| {'AUDITADA':<26}| AUDITADA sin ambiguos")
for nom, L in listas.items():
    cru = [pos(l, set(c["esperado"])) for l, c in zip(L, B)]
    aud = [pos(l, set(AUD[c["sigma_id"]]["aceptadas"])) for l, c in zip(L, B)]
    sin = [p for p, c in zip(aud, B) if not AUD[c["sigma_id"]]["ambiguo"]]
    print(f"{nom:<16}| {res(cru):<26}| {res(aud):<26}| {res(sin)}")
