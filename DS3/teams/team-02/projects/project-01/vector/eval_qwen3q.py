#!/usr/bin/env python3
"""E17: evalua los checkpoints del lado consulta de Qwen3-0.6B (data/ft/q-qwen3/ep*) en A y B (C NO). Denso solo y fusion RRF k=20 con disperso V6.
Uso: .venv/bin/python -I vector/eval_qwen3q.py"""
import json, sys
from pathlib import Path
import numpy as np, torch
sys.path.insert(0, str(Path(__file__).parent))
from exp_sparse import construir
from fusion import rrf
from lab import puesto
from lab_local2 import puesto_fam, resumen
from local_eval import CONJ, lista_densa
from sentence_transformers import SentenceTransformer
INS = "Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
D = np.load("data/emb_local/Qwen__Qwen3-Embedding-0.6B_docs.npy")
sp = construir(expandir_proc=400, expandir_det=150)
print(f"{'checkpoint':<22}| A denso            | B denso exacto     | B fusion exacto    | B fusion familia   | A fusion")
for nom in ["Qwen/Qwen3-Embedding-0.6B", "data/ft/q-qwen3/ep1", "data/ft/q-qwen3/ep2", "data/ft/q-qwen3/ep3"]:
    m = SentenceTransformer(nom, device="cuda", model_kwargs={"torch_dtype": torch.float16}); m.max_seq_length = 96
    r = {}
    for s in "AB":
        Q = m.encode([INS + c["consulta"] for c in CONJ[s]], batch_size=8, normalize_embeddings=True, show_progress_bar=False)
        r[s] = [(lista_densa(Q[i], D, 40), rrf([lista_densa(Q[i], D, 40), sp(c["consulta"], 40)], k=20, top=40), c["esperado"]) for i, c in enumerate(CONJ[s])]
    f = lambda s, j, p=puesto: resumen([p(x[j], x[2]) for x in r[s]])  # noqa: E731
    print(f"{nom.replace('data/ft/q-qwen3/', 'afinado '):<22}| {f('A',0):<19}| {f('B',0):<19}| {f('B',1):<19}| {f('B',1,puesto_fam):<19}| {f('A',1)}", flush=True)
    del m; torch.cuda.empty_cache()
