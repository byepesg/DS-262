#!/usr/bin/env python3
"""E21: Gemini rerank (top-12) sobre la mejor fusion de E20 (v2 + Qwen3 afinado ep1 + disperso, consulta titulo+descripcion). Solo B (C no se toca)."""
import sys
from pathlib import Path
import numpy as np, torch
sys.path.insert(0, str(Path(__file__).parent))
from exp_rico import AUD, B, D, m, pos, res, sp, texto, rrf, lista_densa
from local_eval import tec
from rerank import rerank
from sentence_transformers import SentenceTransformer
INS = "Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
DQ = np.load("data/emb_local/Qwen__Qwen3-Embedding-0.6B_docs.npy")
desc = {}
for c in tec:
    if c["n_fragmento"] == 0:
        t = c["texto"].split(". ", 1); desc[c["entity_id"]] = f"{c['nombre']}: {t[1].split('. ')[0] if len(t) > 1 else ''}"
T = [texto(c, "t+desc") for c in B]
Qv2 = m.encode(["query: " + t for t in T], normalize_embeddings=True, show_progress_bar=False)
q = SentenceTransformer("data/ft/q-qwen3/ep1", device="cuda", model_kwargs={"torch_dtype": torch.float16}); q.max_seq_length = 160
Qq = q.encode([INS + t for t in T], batch_size=8, normalize_embeddings=True, show_progress_bar=False)
F = [rrf([lista_densa(Qv2[i], D, 40), lista_densa(Qq[i], DQ, 40), sp(T[i], 40)], k=20, top=40) for i in range(len(B))]
def ev(nom, L):
    cru = [pos(l, set(c["esperado"])) for l, c in zip(L, B)]; aud = [pos(l, set(AUD[c["sigma_id"]]["aceptadas"])) for l, c in zip(L, B)]
    print(f"{nom:<44}| {res(cru):<22}| {res(aud)}", flush=True)
print(f"{'pipeline (consulta titulo+desc)':<44}| {'CRUDA':<22}| AUDITADA")
ev("fusion v2 + Qwen3 ep1 + disperso", F)
N = 12
RR = [rerank(T[i], [(e, desc[e]) for e in F[i][:N]]) + F[i][N:] for i in range(len(B))]
ev(f"+ rerank Gemini (top-{N}) solo", RR)
ev("+ rerank Gemini fusionado con orden original", [rrf([r[:N], f[:N]], k=20, top=40) for r, f in zip(RR, F)])
# circularidad: aciertos en top-1 que dependen SOLO de etiquetas agregadas por el juez Gemini (regla 5)
def solo_juez(L):
    n = 0
    for l, c in zip(L, B):
        a = AUD[c["sigma_id"]]["aceptadas"]; top = l[0]
        if top in a and all(a[top].startswith("5") for _ in [0]): n += 1
    return n
print(f"\ntop-1 que acierta SOLO por etiqueta del juez Gemini (regla 5): fusion {solo_juez(F)}/40 | rerank Gemini {solo_juez(RR)}/40")
