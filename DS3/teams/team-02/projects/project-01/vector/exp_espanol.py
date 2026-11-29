#!/usr/bin/env python3
"""E24: pipeline sobre 120 alertas sinteticas EN ESPANOL generadas por DeepSeek (tests/espanol/alertas_deepseek.json), 60 tecnicas, 1 corta + 1 larga cada una.
Etiqueta = tecnica con la que se genero la alerta (NO validada por un experto). Conjunto nuevo: ningun componente se ajusto con el. Exacto y por familia (padre/hija)."""
import json, sys
from pathlib import Path
import numpy as np, torch
sys.path.insert(0, str(Path(__file__).parent))
R = Path(__file__).parent.parent
from exp_sparse import construir
from fusion import rrf
from lab_local import BASE, TUNED, cargar_modelo, emb_docs, lista_densa
from local_eval import tec
from reescribir import reescribir
from rerank import rerank
from sentence_transformers import SentenceTransformer
A = json.loads((R / "tests/espanol/alertas_deepseek.json").read_text())
INS = "Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
desc = {}
for c in tec:
    if c["n_fragmento"] == 0:
        t = c["texto"].split(". ", 1); desc[c["entity_id"]] = f"{c['nombre']}: {t[1].split('. ')[0] if len(t) > 1 else ''}"
m = cargar_modelo(TUNED); D = emb_docs(None, BASE, "passage: "); sp = construir(expandir_proc=400, expandir_det=150)
DQ = np.load(R / "data/emb_local/Qwen__Qwen3-Embedding-0.6B_docs.npy")
q = SentenceTransformer("data/ft/q-qwen3/ep1", device="cuda", model_kwargs={"torch_dtype": torch.float16}); q.max_seq_length = 160
T = [a["alerta"] for a in A]
import os
SIN_GEMINI = os.environ.get("SIN_GEMINI") == "1"     # cuota diaria agotada: solo variantes locales
rw = T if SIN_GEMINI else [reescribir(t) for t in T]
Qv = m.encode(["query: " + t for t in T], normalize_embeddings=True, show_progress_bar=False)
Qvr = m.encode(["query: " + t for t in rw], normalize_embeddings=True, show_progress_bar=False)
Qq = q.encode([INS + t for t in T], batch_size=8, normalize_embeddings=True, show_progress_bar=False)
Qqr = q.encode([INS + t for t in rw], batch_size=8, normalize_embeddings=True, show_progress_bar=False)
V = {}
V["a: v2 + disperso"] = [rrf([lista_densa(Qv[i], D, 40), sp(T[i], 40)], k=20, top=40) for i in range(len(A))]
V["b: v2 + Qwen3 ep1 + disperso"] = [rrf([lista_densa(Qv[i], D, 40), lista_densa(Qq[i], DQ, 40), sp(T[i], 40)], k=20, top=40) for i in range(len(A))]
if not SIN_GEMINI:
  V["d: b + reescritura a ingles (6 listas)"] = [rrf([lista_densa(Qv[i], D, 40), lista_densa(Qq[i], DQ, 40), sp(T[i], 40), lista_densa(Qvr[i], D, 40), lista_densa(Qqr[i], DQ, 40), sp(rw[i], 40)], k=20, top=40) for i in range(len(A))]
for k in (() if SIN_GEMINI else ("b: v2 + Qwen3 ep1 + disperso", "d: b + reescritura a ingles (6 listas)")):
    L = V[k]; V[k[0] + "+rerank: " + k[3:] + " + rerank Gemini top-12"] = [rerank(T[i], [(e, desc[e]) for e in L[i][:12]]) + L[i][12:] for i in range(len(A))]
fam = lambda e: e.split(".")[0]  # noqa: E731
def pos(l, a, f):
    ok = (lambda e: fam(e) == fam(a)) if f else (lambda e: e == a)
    p = [i + 1 for i, e in enumerate(l[:10]) if ok(e)]; return min(p) if p else None
def res(ps):
    n = len(ps); return f"{sum(p == 1 for p in ps):>3}/{n} {sum(bool(p) and p <= 3 for p in ps):>3} {sum(bool(p) for p in ps):>3} MRR {sum(1 / p for p in ps if p) / n:.3f}"
print("top1/n top3 top10 MRR (120 alertas; por tipo: 60 cortas / 60 largas)")
print(f"{'pipeline':<58}| {'EXACTO todas':<24}| {'EXACTO corta':<24}| {'EXACTO larga':<24}| FAMILIA todas")
for k, L in V.items():
    e = [pos(l, a["tecnica"], False) for l, a in zip(L, A)]; f = [pos(l, a["tecnica"], True) for l, a in zip(L, A)]
    c = [p for p, a in zip(e, A) if a["tipo"] == "corta"]; g = [p for p, a in zip(e, A) if a["tipo"] == "larga"]
    print(f"{k:<58}| {res(e):<24}| {res(c):<24}| {res(g):<24}| {res(f)}", flush=True)
