#!/usr/bin/env python3
"""E25: modelos entrenados con ingles+espanol (traduccion automatica de los ejemplos de entrenamiento) y fusiones. Examen: 120 alertas en espanol (DeepSeek, no usadas para entrenar) y B (ingles, cruda).
Declarado de antemano: epoca = la mejor en B (ingles) por MRR denso; sopa de pesos solo con alpha=0.5; fusion RRF k=20. C NO se toca."""
import copy, json, sys
from pathlib import Path
import numpy as np, torch
sys.path.insert(0, str(Path(__file__).parent))
R = Path(__file__).parent.parent
from exp_sparse import construir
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
def enc_q(m, textos, prefijo): return m.encode([prefijo + t for t in textos], batch_size=8, normalize_embeddings=True, show_progress_bar=False)
LISTAS = {}   # nombre -> (listas ES, listas B)
def agregar(nombre, m, prefijo, DOC):
    QE, QB = enc_q(m, Tes, prefijo), enc_q(m, Tb, prefijo)
    LISTAS[nombre] = ([lista_densa(QE[i], DOC, 40) for i in range(len(ES))], [lista_densa(QB[i], DOC, 40) for i in range(len(B))])
def qwen(ruta):
    m = SentenceTransformer(ruta, device="cuda", model_kwargs={"torch_dtype": torch.float16}); m.max_seq_length = 160; return m
# --- Qwen3: ingles (ep1) y ingles+espanol (mejor epoca en B)
agregar("Qwen3 EN (ep1)", q := qwen("data/ft/q-qwen3/ep1"), INS, DQ); del q; torch.cuda.empty_cache()
mejor, mejor_ep = -1, None
for ep in (1, 2, 3):
    q = qwen(f"data/ft/q-qwen3-es/ep{ep}"); agregar(f"Qwen3 EN+ES ep{ep}", q, INS, DQ)
    s = sum(1 / pos(l, set(c["esperado"])) for l, c in zip(LISTAS[f"Qwen3 EN+ES ep{ep}"][1], B) if pos(l, set(c["esperado"])))
    if s > mejor: mejor, mejor_ep = s, ep
    del q; torch.cuda.empty_cache()
print(f"epoca elegida por B (ingles): ep{mejor_ep}", flush=True)
# --- sopa de pesos EN + EN+ES (alpha 0.5)
a = SentenceTransformer("data/ft/q-qwen3/ep1", device="cpu"); b = SentenceTransformer(f"data/ft/q-qwen3-es/ep{mejor_ep}", device="cpu")
sb = b.state_dict(); sd = {k: (v.float() * 0.5 + sb[k].float() * 0.5).to(v.dtype) if v.is_floating_point() else v for k, v in a.state_dict().items()}
a.load_state_dict(sd); a = a.half().to("cuda"); a.max_seq_length = 160
agregar("Sopa pesos Qwen3 (EN ep1 + EN+ES)", a, INS, DQ); del a, b; torch.cuda.empty_cache()
# --- e5 EN+ES
e5 = cargar_modelo("data/ft/q-e5-base-aegis-es"); agregar("e5 EN+ES", e5, "query: ", D)
e5v2 = cargar_modelo(TUNED); agregar("e5 v2 (EN)", e5v2, "query: ", D)
sp = construir(expandir_proc=400, expandir_det=150)
SPES = [sp(t, 40) for t in Tes]; SPB = [sp(t, 40) for t in Tb]
nombres = list(LISTAS)
def fusion(*ns, con_disperso=False):
    es = [rrf([LISTAS[n][0][i] for n in ns] + ([SPES[i]] if con_disperso else []), k=20, top=40) for i in range(len(ES))]
    bb = [rrf([LISTAS[n][1][i] for n in ns] + ([SPB[i]] if con_disperso else []), k=20, top=40) for i in range(len(B))]
    return es, bb
V = {n: LISTAS[n] for n in nombres}
q_es = f"Qwen3 EN+ES ep{mejor_ep}"
V[f"FUSION: {q_es} + e5 EN+ES"] = fusion(q_es, "e5 EN+ES")
V[f"FUSION: {q_es} + e5 EN+ES + Qwen3 EN"] = fusion(q_es, "e5 EN+ES", "Qwen3 EN (ep1)")
V["FUSION: sopa Qwen3 + e5 EN+ES"] = fusion("Sopa pesos Qwen3 (EN ep1 + EN+ES)", "e5 EN+ES")
V[f"FUSION: {q_es} + e5 EN+ES + disperso"] = fusion(q_es, "e5 EN+ES", con_disperso=True)
print("\ntop1/n top3 top10 MRR   |  ESPANOL (120 alertas)                  |  B ingles (titulo, cruda)")
print(f"{'modelo / fusion':<46}| {'EXACTO':<20}| {'FAMILIA':<20}| {'EXACTO B':<20}")
for n, (es, bb) in V.items():
    print(f"{n:<46}| {res([pos(l, {a['tecnica']}) for l, a in zip(es, ES)]):<20}| {res([pos(l, {a['tecnica']}, True) for l, a in zip(es, ES)]):<20}| {res([pos(l, set(c['esperado'])) for l, c in zip(bb, B)])}", flush=True)
