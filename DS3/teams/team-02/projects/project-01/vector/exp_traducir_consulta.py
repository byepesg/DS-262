#!/usr/bin/env python3
"""E32: traducir la consulta al ingles (Helsinki-NLP/opus-mt-es-en, local, GPU) y usar el pipeline en ingles. Conjuntos: 120 consultas de operador y 120 alertas de telemetria.
Se compara contra la consulta en espanol con el modelo final (op10). C NO se toca. Sin Gemini."""
import json, sys
from pathlib import Path
import numpy as np, torch
sys.path.insert(0, str(Path(__file__).parent))
R = Path(__file__).parent.parent
from exp_sparse import construir
from fusion import rrf
from lab_local import BASE, TUNED, cargar_modelo, emb_docs, lista_densa
from sentence_transformers import SentenceTransformer
from transformers import MarianMTModel, MarianTokenizer
OP = json.loads((R / "tests/espanol/consultas_operador.json").read_text()); AL = json.loads((R / "tests/espanol/alertas_deepseek.json").read_text())
Top, Tal = [a["consulta"] for a in OP], [a["alerta"] for a in AL]
N = "Helsinki-NLP/opus-mt-es-en"; tk = MarianTokenizer.from_pretrained(N); mt = MarianMTModel.from_pretrained(N, dtype=torch.float16).cuda().eval()
def trad(T):
    out = []
    for i in range(0, len(T), 32):
        e = tk(T[i:i + 32], return_tensors="pt", padding=True, truncation=True, max_length=256).to("cuda")
        with torch.no_grad(): g = mt.generate(**e, num_beams=4, max_new_tokens=256)
        out += tk.batch_decode(g, skip_special_tokens=True)
    return out
Eop, Eal = trad(Top), trad(Tal); del mt; torch.cuda.empty_cache()
json.dump({"operador": Eop, "alertas": Eal}, open(R / "tests/espanol/traducidas_en.json", "w"), ensure_ascii=False, indent=1)
print("ejemplos de traduccion:", *[f"\n  ES: {a[:85]}\n  EN: {b[:85]}" for a, b in list(zip(Top, Eop))[:2]], flush=True)
INS = "Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
D = emb_docs(None, BASE, "passage: "); DQ = np.load(R / "data/emb_local/Qwen__Qwen3-Embedding-0.6B_docs.npy"); sp = construir(expandir_proc=400, expandir_det=150)
v2 = cargar_modelo(TUNED)
def qw(r): m = SentenceTransformer(r, device="cuda", model_kwargs={"torch_dtype": torch.float16}); m.max_seq_length = 192; return m
fam = lambda e: e.split(".")[0]  # noqa: E731
def pos(l, a, f=False):
    ok = (lambda e: fam(e) == fam(a)) if f else (lambda e: e == a)
    p = [i + 1 for i, e in enumerate(l[:10]) if ok(e)]; return min(p) if p else None
def res(ps):
    k = len(ps); return f"{sum(p == 1 for p in ps):>3}/{k:<3}{sum(bool(p) and p <= 3 for p in ps):>3} {sum(bool(p) for p in ps):>3} {sum(1 / p for p in ps if p) / k:.3f}"
V = {}   # nombre -> (listas operador, listas alertas)
def densa(m, pref, DOC, TO, TA): 
    return [[lista_densa(q[i], DOC, 40) for i in range(120)] for q in (m.encode([pref + t for t in TO], batch_size=8, normalize_embeddings=True, show_progress_bar=False), m.encode([pref + t for t in TA], batch_size=8, normalize_embeddings=True, show_progress_bar=False))]
qop = qw("data/ft/q-qwen3-op10/ep3"); V["ES directo: Qwen3 op10 (el actual)"] = densa(qop, INS, DQ, Top, Tal)
V["EN traducido: Qwen3 op10"] = densa(qop, INS, DQ, Eop, Eal); del qop; torch.cuda.empty_cache()
q1 = qw("data/ft/q-qwen3/ep1"); V["EN traducido: Qwen3 ep1 (el de B y C)"] = densa(q1, INS, DQ, Eop, Eal)
V["EN traducido: v2 e5 denso"] = densa(v2, "query: ", D, Eop, Eal)
V["EN traducido: disperso V6 solo"] = [[sp(t, 40) for t in Eop], [sp(t, 40) for t in Eal]]
V["EN traducido: pipeline B/C (v2 + Qwen3 ep1 + disperso)"] = [[rrf([a, b, c], k=20, top=40) for a, b, c in zip(V["EN traducido: v2 e5 denso"][j], V["EN traducido: Qwen3 ep1 (el de B y C)"][j], V["EN traducido: disperso V6 solo"][j])] for j in (0, 1)]
V["EN traducido: v2 + Qwen3 op10 + disperso"] = [[rrf([a, b, c], k=20, top=40) for a, b, c in zip(V["EN traducido: v2 e5 denso"][j], V["EN traducido: Qwen3 op10"][j], V["EN traducido: disperso V6 solo"][j])] for j in (0, 1)]
V["ES + EN: Qwen3 op10 (ES) + op10 (EN traducido)"] = [[rrf([a, b], k=20, top=40) for a, b in zip(V["ES directo: Qwen3 op10 (el actual)"][j], V["EN traducido: Qwen3 op10"][j])] for j in (0, 1)]
V["ES+EN completo: op10 ES + op10 EN + v2 EN + disperso EN"] = [[rrf([a, b, c, d], k=20, top=40) for a, b, c, d in zip(V["ES directo: Qwen3 op10 (el actual)"][j], V["EN traducido: Qwen3 op10"][j], V["EN traducido: v2 e5 denso"][j], V["EN traducido: disperso V6 solo"][j])] for j in (0, 1)]
print("\ntop1/n top3 top10 MRR")
print(f"{'variante':<58}| {'OPERADOR exacto':<22}| {'OPERADOR familia':<22}| {'ALERTAS exacto':<22}")
for k, (lo, la) in V.items():
    print(f"{k:<58}| {res([pos(l, a['tecnica']) for l, a in zip(lo, OP)]):<22}| {res([pos(l, a['tecnica'], True) for l, a in zip(lo, OP)]):<22}| {res([pos(l, a['tecnica']) for l, a in zip(la, AL)])}", flush=True)
