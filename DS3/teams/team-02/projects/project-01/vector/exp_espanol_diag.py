#!/usr/bin/env python3
"""E24b: diagnostico por canal en las 120 alertas en espanol (sin Gemini): disperso solo, v2 denso solo, Qwen3 ep1 denso solo."""
import json, sys
from pathlib import Path
import numpy as np, torch
sys.path.insert(0, str(Path(__file__).parent))
R = Path(__file__).parent.parent
from exp_sparse import construir
from lab_local import BASE, TUNED, cargar_modelo, emb_docs, lista_densa
from sentence_transformers import SentenceTransformer
A = json.loads((R / "tests/espanol/alertas_deepseek.json").read_text()); T = [a["alerta"] for a in A]
INS = "Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
m = cargar_modelo(TUNED); D = emb_docs(None, BASE, "passage: "); sp = construir(expandir_proc=400, expandir_det=150)
DQ = np.load(R / "data/emb_local/Qwen__Qwen3-Embedding-0.6B_docs.npy")
q = SentenceTransformer("data/ft/q-qwen3/ep1", device="cuda", model_kwargs={"torch_dtype": torch.float16}); q.max_seq_length = 160
Qv = m.encode(["query: " + t for t in T], normalize_embeddings=True, show_progress_bar=False)
Qq = q.encode([INS + t for t in T], batch_size=8, normalize_embeddings=True, show_progress_bar=False)
V = {"disperso solo": [sp(t, 40) for t in T], "v2 denso solo": [lista_densa(Qv[i], D, 40) for i in range(len(A))], "Qwen3 ep1 denso solo": [lista_densa(Qq[i], DQ, 40) for i in range(len(A))]}
fam = lambda e: e.split(".")[0]  # noqa: E731
def pos(l, a, f):
    ok = (lambda e: fam(e) == fam(a)) if f else (lambda e: e == a)
    p = [i + 1 for i, e in enumerate(l[:10]) if ok(e)]; return min(p) if p else None
def res(ps):
    n = len(ps); return f"{sum(p == 1 for p in ps):>3}/{n} {sum(bool(p) and p <= 3 for p in ps):>3} {sum(bool(p) for p in ps):>3} MRR {sum(1 / p for p in ps if p) / n:.3f}"
print(f"{'canal':<24}| {'EXACTO':<24}| FAMILIA")
for k, L in V.items():
    print(f"{k:<24}| {res([pos(l, a['tecnica'], False) for l, a in zip(L, A)]):<24}| {res([pos(l, a['tecnica'], True) for l, a in zip(L, A)])}")
