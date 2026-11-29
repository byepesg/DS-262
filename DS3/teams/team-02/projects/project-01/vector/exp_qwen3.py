#!/usr/bin/env python3
"""E14: Qwen3-Embedding-0.6B sin entrenar, en GPU fp16, solo denso. Solo A y B (C no se toca). Uso: .venv/bin/python -I vector/exp_qwen3.py"""
import sys, time
from pathlib import Path
import numpy as np, torch
sys.path.insert(0, str(Path(__file__).parent))
from lab import puesto
from lab_local2 import puesto_fam, resumen
from local_eval import CONJ, lista_densa, tec
from sentence_transformers import SentenceTransformer
NOM = "Qwen/Qwen3-Embedding-0.6B"
INS = "Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
m = SentenceTransformer(NOM, device="cuda", model_kwargs={"torch_dtype": torch.float16}); m.max_seq_length = 384
t0 = time.time()
D = m.encode([c["texto"] for c in tec], batch_size=4, normalize_embeddings=True, show_progress_bar=False)
print(f"docs {D.shape} en {time.time()-t0:.0f}s | GPU max {torch.cuda.max_memory_allocated()/1e9:.2f} GB", flush=True)
np.save("data/emb_local/Qwen__Qwen3-Embedding-0.6B_docs.npy", D)
print("denso solo (top1/n top3 top10 MRR)         | A                  | B exacto           | B familia")
for pref, nombre in ((INS, "con instruccion"), ("", "sin instruccion")):
    r = {}
    for s in "AB":
        Q = m.encode([pref + c["consulta"] for c in CONJ[s]], batch_size=8, normalize_embeddings=True, show_progress_bar=False)
        r[s] = [(lista_densa(Q[i], D, 40), c["esperado"]) for i, c in enumerate(CONJ[s])]
    print(f"{'Qwen3-0.6B ' + nombre:<43}| {resumen([puesto(l, e) for l, e in r['A']]):<19}| {resumen([puesto(l, e) for l, e in r['B']]):<19}| {resumen([puesto_fam(l, e) for l, e in r['B']])}")
