#!/usr/bin/env python3
"""E22: EXAMEN FINAL en C, UNA sola vez (se niega a repetirse). Configuracion fijada de antemano:
consulta = titulo + descripcion; RRF k=20 de [denso v2 e5-base afinado, denso Qwen3-0.6B afinado ep1 (con instruccion), disperso V6];
variante A = esa fusion; variante B = A + rerank Gemini (flash-lite) top-12 'solo'. Etiquetas: cruda y auditada (tests/auditoria_C.json, congelado antes)."""
import json, sys
from pathlib import Path
import numpy as np, torch, yaml
sys.path.insert(0, str(Path(__file__).parent))
R = Path(__file__).parent.parent
SAL = R / "data" / "exp_C_final_E22.txt"
if SAL.exists():
    raise SystemExit(f"{SAL} ya existe: C se evalua UNA sola vez. Abortando.")
from exp_sparse import construir
from fusion import rrf
from lab_local import BASE, TUNED, cargar_modelo, emb_docs, lista_densa
from local_eval import tec
from rerank import rerank
from sentence_transformers import SentenceTransformer
C = json.loads((R / "tests/casos_sigma_C_congelado.json").read_text()); AUD = json.loads((R / "tests/auditoria_C.json").read_text())
INS = "Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
def texto(c):
    r = yaml.safe_load((R / "data/raw/sigma-src" / c["archivo"]).read_text())
    return f"{c['consulta']}. {' '.join(str(r.get('description', '')).split())}"
desc = {}
for c in tec:
    if c["n_fragmento"] == 0:
        t = c["texto"].split(". ", 1); desc[c["entity_id"]] = f"{c['nombre']}: {t[1].split('. ')[0] if len(t) > 1 else ''}"
m = cargar_modelo(TUNED); D = emb_docs(None, BASE, "passage: "); sp = construir(expandir_proc=400, expandir_det=150)
DQ = np.load(R / "data/emb_local/Qwen__Qwen3-Embedding-0.6B_docs.npy")
T = [texto(c) for c in C]
Qv = m.encode(["query: " + t for t in T], normalize_embeddings=True, show_progress_bar=False)
q = SentenceTransformer("data/ft/q-qwen3/ep1", device="cuda", model_kwargs={"torch_dtype": torch.float16}); q.max_seq_length = 160
Qq = q.encode([INS + t for t in T], batch_size=8, normalize_embeddings=True, show_progress_bar=False)
F = [rrf([lista_densa(Qv[i], D, 40), lista_densa(Qq[i], DQ, 40), sp(T[i], 40)], k=20, top=40) for i in range(len(C))]
RR = [rerank(T[i], [(e, desc[e]) for e in F[i][:12]]) + F[i][12:] for i in range(len(C))]
def pos(l, b):
    p = [i + 1 for i, e in enumerate(l[:10]) if e in b]; return min(p) if p else None
def res(ps):
    n = len(ps); return f"{sum(p == 1 for p in ps):>2}/{n} {sum(bool(p) and p <= 3 for p in ps):>2} {sum(bool(p) for p in ps):>2} MRR {sum(1 / p for p in ps if p) / n:.3f}"
lin = ["C (40 casos). top1/n top3 top10 MRR", f"{'pipeline':<40}| {'CRUDA':<22}| {'AUDITADA':<22}| AUDITADA sin ambiguos"]
for nom, L in (("A: fusion v2 + Qwen3 ep1 + disperso", F), ("B: A + rerank Gemini top-12", RR)):
    cru = [pos(l, set(c["esperado"])) for l, c in zip(L, C)]; aud = [pos(l, set(AUD[c["sigma_id"]]["aceptadas"])) for l, c in zip(L, C)]
    sin = [p for p, c in zip(aud, C) if not AUD[c["sigma_id"]]["ambiguo"]]
    lin.append(f"{nom:<40}| {res(cru):<22}| {res(aud):<22}| {res(sin)}")
SAL.write_text("\n".join(lin) + "\n"); print("\n".join(lin))
