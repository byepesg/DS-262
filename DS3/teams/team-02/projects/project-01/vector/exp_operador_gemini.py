#!/usr/bin/env python3
"""E28: consultas del operador (120, espanol) con Gemini: reescritura a ingles y rerank (top-12). Cuota gratuita: ~360 llamadas. Solo este conjunto; C no se toca."""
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
OP = json.loads((R / "tests/espanol/consultas_operador.json").read_text()); T = [a["consulta"] for a in OP]
INS = "Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
desc = {}
for c in tec:
    if c["n_fragmento"] == 0:
        t = c["texto"].split(". ", 1); desc[c["entity_id"]] = f"{c['nombre']}: {t[1].split('. ')[0] if len(t) > 1 else ''}"
m = cargar_modelo(TUNED); D = emb_docs(None, BASE, "passage: "); sp = construir(expandir_proc=400, expandir_det=150)
DQ = np.load(R / "data/emb_local/Qwen__Qwen3-Embedding-0.6B_docs.npy")
q = SentenceTransformer("data/ft/q-qwen3/ep1", device="cuda", model_kwargs={"torch_dtype": torch.float16}); q.max_seq_length = 160
rw = [reescribir(t) for t in T]
print("ejemplos de reescritura:", *[f"\n  {a['consulta'][:80]}  =>  {r}" for a, r in list(zip(OP, rw))[:3]], flush=True)
enc = lambda mod, tx, p: mod.encode([p + x for x in tx], batch_size=8, normalize_embeddings=True, show_progress_bar=False)  # noqa: E731
Qv, Qvr, Qq, Qqr = enc(m, T, "query: "), enc(m, rw, "query: "), enc(q, T, INS), enc(q, rw, INS)
n = len(OP); V = {}
V["Qwen3 ep1 denso solo (ref. E27)"] = [lista_densa(Qq[i], DQ, 40) for i in range(n)]
V["fusion v2 + Qwen3 ep1 + disperso"] = [rrf([lista_densa(Qv[i], D, 40), lista_densa(Qq[i], DQ, 40), sp(T[i], 40)], k=20, top=40) for i in range(n)]
V["6 listas (con reescritura a ingles)"] = [rrf([lista_densa(Qv[i], D, 40), lista_densa(Qq[i], DQ, 40), sp(T[i], 40), lista_densa(Qvr[i], D, 40), lista_densa(Qqr[i], DQ, 40), sp(rw[i], 40)], k=20, top=40) for i in range(n)]
V["Qwen3 ep1 + reescritura (2 listas densas)"] = [rrf([lista_densa(Qq[i], DQ, 40), lista_densa(Qqr[i], DQ, 40)], k=20, top=40) for i in range(n)]
for base in ("Qwen3 ep1 denso solo (ref. E27)", "6 listas (con reescritura a ingles)"):
    L = V[base]; V[base.split(" (")[0] + " + RERANK Gemini top-12"] = [rerank(T[i], [(e, desc[e]) for e in L[i][:12]]) + L[i][12:] for i in range(n)]
fam = lambda e: e.split(".")[0]  # noqa: E731
def pos(l, a, f):
    ok = (lambda e: fam(e) == fam(a)) if f else (lambda e: e == a)
    p = [i + 1 for i, e in enumerate(l[:10]) if ok(e)]; return min(p) if p else None
def res(ps):
    k = len(ps); return f"{sum(p == 1 for p in ps):>3}/{k} {sum(bool(p) and p <= 3 for p in ps):>3} {sum(bool(p) for p in ps):>3} MRR {sum(1 / p for p in ps if p) / k:.3f}"
print(f"\n{'variante (consultas del operador, 120)':<48}| {'EXACTO':<24}| {'FAMILIA':<24}| breve / detallada (exacto MRR)")
for k, L in V.items():
    e = [pos(l, a["tecnica"], False) for l, a in zip(L, OP)]; f = [pos(l, a["tecnica"], True) for l, a in zip(L, OP)]
    br = [p for p, a in zip(e, OP) if a["tipo"] == "breve"]; de = [p for p, a in zip(e, OP) if a["tipo"] == "detallada"]
    print(f"{k:<48}| {res(e):<24}| {res(f):<24}| {sum(1 / p for p in br if p) / len(br):.3f} / {sum(1 / p for p in de if p) / len(de):.3f}", flush=True)
