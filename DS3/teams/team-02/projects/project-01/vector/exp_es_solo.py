#!/usr/bin/env python3
"""E26: modelos entrenados SOLO en espanol (traduccion automatica), fusion con los de ingles y enrutamiento por idioma. Examen: 120 alertas en espanol y B (ingles, titulo). C NO se toca.
Declarado de antemano: epoca de Qwen3 solo-es = la mejor en B (denso); enrutamiento = modelo ES para alertas en espanol y modelo EN para ingles (aqui el idioma es conocido por conjunto)."""
import json, sys
from pathlib import Path
import numpy as np, torch
sys.path.insert(0, str(Path(__file__).parent))
R = Path(__file__).parent.parent
from fusion import rrf
from lab_local import BASE, TUNED, cargar_modelo, emb_docs, lista_densa
from local_eval import CONJ
from sentence_transformers import SentenceTransformer
ES = json.loads((R / "tests/espanol/alertas_deepseek.json").read_text()); B = CONJ["B"]
INS = "Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
D = emb_docs(None, BASE, "passage: "); DQ = np.load(R / "data/emb_local/Qwen__Qwen3-Embedding-0.6B_docs.npy")
Tes = [a["alerta"] for a in ES]; Tb = [c["consulta"] for c in B]
fam = lambda e: e.split(".")[0]  # noqa: E731
def pos(l, buenas, f=False):
    ok = (lambda e: fam(e) in {fam(b) for b in buenas}) if f else (lambda e: e in buenas)
    p = [i + 1 for i, e in enumerate(l[:10]) if ok(e)]; return min(p) if p else None
def res(ps):
    n = len(ps); return f"{sum(p == 1 for p in ps):>3}/{n:<3}{sum(bool(p) and p <= 3 for p in ps):>3} {sum(bool(p) for p in ps):>3} {sum(1 / p for p in ps if p) / n:.3f}"
def enc(m, t, pref): return m.encode([pref + x for x in t], batch_size=8, normalize_embeddings=True, show_progress_bar=False)
L = {}
def agregar(n, m, pref, DOC):
    a, b = enc(m, Tes, pref), enc(m, Tb, pref)
    L[n] = ([lista_densa(a[i], DOC, 40) for i in range(len(ES))], [lista_densa(b[i], DOC, 40) for i in range(len(B))])
def qwen(r):
    m = SentenceTransformer(r, device="cuda", model_kwargs={"torch_dtype": torch.float16}); m.max_seq_length = 160; return m
q = qwen("data/ft/q-qwen3/ep1"); agregar("Qwen3 EN", q, INS, DQ); del q; torch.cuda.empty_cache()
mejor, mep = -1, None
for ep in (1, 2, 3):
    q = qwen(f"data/ft/q-qwen3-soloes/ep{ep}"); agregar(f"Qwen3 solo-ES ep{ep}", q, INS, DQ)
    s = sum(1 / pos(l, set(c["esperado"])) for l, c in zip(L[f"Qwen3 solo-ES ep{ep}"][1], B) if pos(l, set(c["esperado"])))
    if s > mejor: mejor, mep = s, ep
    del q; torch.cuda.empty_cache()
print(f"epoca Qwen3 solo-ES elegida por B: ep{mep}", flush=True)
agregar("e5 v2 EN", cargar_modelo(TUNED), "query: ", D)
agregar("e5 solo-ES", cargar_modelo("data/ft/q-e5-base-aegis-soloes"), "query: ", D)
qes = f"Qwen3 solo-ES ep{mep}"
def fus(*ns): return ([rrf([L[n][0][i] for n in ns], k=20, top=40) for i in range(len(ES))], [rrf([L[n][1][i] for n in ns], k=20, top=40) for i in range(len(B))])
V = {n: L[n] for n in L}
V[f"FUSION Qwen3 EN + {qes}"] = fus("Qwen3 EN", qes)
V["FUSION e5 v2 EN + e5 solo-ES"] = fus("e5 v2 EN", "e5 solo-ES")
V[f"FUSION Qwen3 EN + {qes} + e5 v2 EN + e5 solo-ES"] = fus("Qwen3 EN", qes, "e5 v2 EN", "e5 solo-ES")
V[f"ENRUTADO: ES->{qes} / EN->Qwen3 EN"] = (L[qes][0], L["Qwen3 EN"][1])
V["ENRUTADO: ES->Qwen3 solo-ES + e5 solo-ES (fusion) / EN->Qwen3 EN + e5 v2 (fusion)"] = (fus(qes, "e5 solo-ES")[0], fus("Qwen3 EN", "e5 v2 EN")[1])
print("\ntop1/n top3 top10 MRR")
print(f"{'modelo / fusion':<82}| {'ES EXACTO':<20}| {'ES FAMILIA':<20}| {'B EXACTO (ingles)':<20}")
for n, (es, bb) in V.items():
    print(f"{n:<82}| {res([pos(l, {a['tecnica']}) for l, a in zip(es, ES)]):<20}| {res([pos(l, {a['tecnica']}, True) for l, a in zip(es, ES)]):<20}| {res([pos(l, set(c['esperado'])) for l, c in zip(bb, B)])}", flush=True)
