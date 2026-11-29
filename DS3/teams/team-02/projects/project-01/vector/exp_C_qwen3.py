#!/usr/bin/env python3
"""E16: UNICA evaluacion de C con Qwen3-Embedding-0.6B sin entrenar, con instruccion, solo denso (pedida por Miguel; C queda VISTO).
Reutiliza los vectores de documentos de E14. Uso: .venv/bin/python -I vector/exp_C_qwen3.py"""
import json, sys
from pathlib import Path
import numpy as np, torch
sys.path.insert(0, str(Path(__file__).parent))
from lab import puesto
from lab_local2 import puesto_fam, resumen
from local_eval import lista_densa
from sentence_transformers import SentenceTransformer
C = json.loads((Path(__file__).parent.parent / "tests" / "casos_sigma_C_congelado.json").read_text())
INS = "Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
D = np.load("data/emb_local/Qwen__Qwen3-Embedding-0.6B_docs.npy")
m = SentenceTransformer("Qwen/Qwen3-Embedding-0.6B", device="cuda", model_kwargs={"torch_dtype": torch.float16}); m.max_seq_length = 384
Q = m.encode([INS + c["consulta"] for c in C], batch_size=8, normalize_embeddings=True, show_progress_bar=False)
r = [(lista_densa(Q[i], D, 40), c["esperado"]) for i, c in enumerate(C)]
print(f"casos C: {len(C)}\n(top1/n top3 top10 MRR)   exacto: {resumen([puesto(l, e) for l, e in r])} | familia: {resumen([puesto_fam(l, e) for l, e in r])}")
