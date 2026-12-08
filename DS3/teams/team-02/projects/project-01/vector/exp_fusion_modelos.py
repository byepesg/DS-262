#!/usr/bin/env python3
"""E20: fusion de modelos densos (v2 e5 afinado + Qwen3-0.6B base o afinado ep1) + disperso V6, consulta titulo+descripcion. Solo B (C no se toca). GPU solo para Qwen3."""
import json, sys
from pathlib import Path
import numpy as np, torch
sys.path.insert(0, str(Path(__file__).parent))
from exp_rico import AUD, B, D, m, pos, res, sp, texto, rrf, lista_densa
from sentence_transformers import SentenceTransformer
INS = "Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
DQ = np.load("data/emb_local/Qwen__Qwen3-Embedding-0.6B_docs.npy")
T = [texto(c, "t+desc") for c in B]
Qv2 = m.encode(["query: " + t for t in T], normalize_embeddings=True, show_progress_bar=False)
dv2 = [lista_densa(Qv2[i], D, 40) for i in range(len(B))]; sps = [sp(t, 40) for t in T]
dq = {}
for nom in ["Qwen/Qwen3-Embedding-0.6B", "data/ft/q-qwen3/ep1"]:
    q = SentenceTransformer(nom, device="cuda", model_kwargs={"torch_dtype": torch.float16}); q.max_seq_length = 160
    Q = q.encode([INS + t for t in T], batch_size=8, normalize_embeddings=True, show_progress_bar=False)
    dq[nom] = [lista_densa(Q[i], DQ, 40) for i in range(len(B))]; del q; torch.cuda.empty_cache()
def ev(nom, L):
    cru = [pos(l, set(c["esperado"])) for l, c in zip(L, B)]; aud = [pos(l, set(AUD[c["sigma_id"]]["aceptadas"])) for l, c in zip(L, B)]
    print(f"{nom:<40}| {res(cru):<22}| {res(aud)}", flush=True)
print(f"{'fusion (consulta titulo+desc)':<40}| {'CRUDA':<22}| AUDITADA")
ev("v2 + disperso (E19)", [rrf([a, s], k=20, top=40) for a, s in zip(dv2, sps)])
for nom, lab in (("Qwen/Qwen3-Embedding-0.6B", "Qwen3 base"), ("data/ft/q-qwen3/ep1", "Qwen3 afinado ep1")):
    ev(f"{lab} + disperso", [rrf([a, s], k=20, top=40) for a, s in zip(dq[nom], sps)])
    ev(f"v2 + {lab} + disperso", [rrf([a, b, s], k=20, top=40) for a, b, s in zip(dv2, dq[nom], sps)])
