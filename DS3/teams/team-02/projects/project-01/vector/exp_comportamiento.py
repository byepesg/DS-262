#!/usr/bin/env python3
"""E27/E28: indice por COMPORTAMIENTO: un vector por cada ejemplo de procedimiento de ATT&CK (sin el nombre de la herramienta), puntaje por tecnica = max (o media de los 3 mejores).
Consultas: 120 alertas en espanol y B (titulo+descripcion). Solo A/B/espanol; C no se toca. Qwen3-0.6B (base y afinado ep1) en GPU."""
import json, re, sys
from collections import defaultdict
from pathlib import Path
import numpy as np, torch, yaml
sys.path.insert(0, str(Path(__file__).parent))
R = Path(__file__).parent.parent
from expansion import limpiar
from fusion import rrf
from lab_local import lista_densa
from local_eval import CONJ
from sentence_transformers import SentenceTransformer
stix = json.loads((R / "data/raw/enterprise-attack-20.1.json").read_text())["objects"]; por_id = {o["id"]: o for o in stix}
tec = {o["id"]: next((r["external_id"] for r in o.get("external_references", []) if r.get("source_name") == "mitre-attack"), None) for o in stix if o["type"] == "attack-pattern"}
vivo = lambda o: o and not o.get("revoked") and not o.get("x_mitre_deprecated")  # noqa: E731
beh = defaultdict(list)
for r in stix:
    if r["type"] == "relationship" and r["relationship_type"] == "uses" and not r.get("revoked") and r["target_ref"] in tec:
        s = por_id.get(r["source_ref"])
        if s and s["type"] in ("malware", "tool") and vivo(s):
            d = " ".join(limpiar(r.get("description", "")).split())
            if len(d.split()) >= 5: beh[tec[r["target_ref"]]].append(d[:400])
ents = json.load(open(R / "colab/bundle_q/ents.json")); ents_con = [e for e in ents if beh.get(e)]
frases = [(e, d) for e in ents_con for d in beh[e]]
print(f"frases de comportamiento: {len(frases)} | tecnicas con alguna: {len(ents_con)}/{len(ents)}", flush=True)
ES = json.loads((R / "tests/espanol/alertas_deepseek.json").read_text()); B = CONJ["B"]
def texto_b(c):
    r = yaml.safe_load((R / "data/raw/sigma-src" / c["archivo"]).read_text()); return f"{c['consulta']}. {' '.join(str(r.get('description', '')).split())}"
OP = json.loads((R / "tests/espanol/consultas_operador.json").read_text())
Tes = [a["alerta"] for a in ES]; Tb = [texto_b(c) for c in B]; Top = [a["consulta"] for a in OP]
INS = "Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
INS2 = "Instruct: Given a security alert, retrieve the observed attacker behavior it matches\nQuery:"
fam = lambda e: e.split(".")[0]  # noqa: E731
def pos(l, buenas, f=False):
    ok = (lambda e: fam(e) in {fam(b) for b in buenas}) if f else (lambda e: e in buenas)
    p = [i + 1 for i, e in enumerate(l[:10]) if ok(e)]; return min(p) if p else None
def res(ps):
    n = len(ps); return f"{sum(p == 1 for p in ps):>3}/{n:<3}{sum(bool(p) and p <= 3 for p in ps):>3} {sum(bool(p) for p in ps):>3} {sum(1 / p for p in ps if p) / n:.3f}"
def modelo(r):
    m = SentenceTransformer(r, device="cuda", model_kwargs={"torch_dtype": torch.float16}); m.max_seq_length = 160; return m
DQ = np.load(R / "data/emb_local/Qwen__Qwen3-Embedding-0.6B_docs.npy")
tecs_chunks = [json.loads(l) for l in open(R / "data/chunks_attack.jsonl")]; tecs_chunks = [c for c in tecs_chunks if c["tipo"] == "Technique"]
m0 = modelo("Qwen/Qwen3-Embedding-0.6B")
_cf = R / "data/emb_local/comportamiento_qwen3base.npy"
if _cf.exists(): FB = np.load(_cf)
else:
    FB = m0.encode([d for _, d in frases], batch_size=32, normalize_embeddings=True, show_progress_bar=False)   # vectores de comportamiento (modelo base)
    np.save(_cf, FB)
print("vectores de comportamiento listos", FB.shape, flush=True)
idx = defaultdict(list)
for i, (e, _) in enumerate(frases): idx[e].append(i)
def por_comportamiento(Q, k3=False):
    S = Q @ FB.T; out = []
    for s in S:
        pts = {e: (np.sort(s[ii])[-3:].mean() if k3 else s[ii].max()) for e, ii in idx.items()}
        out.append(sorted(pts, key=lambda e: -pts[e])[:40])
    return out
def consultas(m, T, pref): return m.encode([pref + t for t in T], batch_size=8, normalize_embeddings=True, show_progress_bar=False)
res_tab = {}
def correr(nombre, mq, pref):
    Q = [consultas(mq, T, pref) for T in (Tes, Tb, Top)]
    tec_ = [[lista_densa(q[i], DQ, 40) for i in range(len(q))] for q in Q]
    beh_ = [por_comportamiento(q) for q in Q]; b3_ = [por_comportamiento(q, True) for q in Q]
    res_tab[f"{nombre}: solo vector de tecnica"] = tuple(tec_)
    res_tab[f"{nombre}: solo comportamiento (max)"] = tuple(beh_)
    res_tab[f"{nombre}: solo comportamiento (media top-3)"] = tuple(b3_)
    res_tab[f"{nombre}: FUSION tecnica + comportamiento(max)"] = tuple([rrf([x, y], k=20, top=40) for x, y in zip(ta, be)] for ta, be in zip(tec_, beh_))
correr("Qwen3 base + instruccion tecnica", m0, INS)
correr("Qwen3 base + instruccion comportamiento", m0, INS2); del m0; torch.cuda.empty_cache()
correr("Qwen3 ep1 (afinado) + instruccion tecnica", modelo("data/ft/q-qwen3/ep1"), INS)
print("\ntop1/n top3 top10 MRR")
print(f"{'variante':<66}| {'ALERTAS ES exacto':<24}| {'OPERADOR ES exacto':<24}| {'OPERADOR familia':<22}| {'B titulo+desc exacto':<20}")
for n, (es, bb, op) in res_tab.items():
    print(f"{n:<66}| {res([pos(l, {a['tecnica']}) for l, a in zip(es, ES)]):<24}| {res([pos(l, {a['tecnica']}) for l, a in zip(op, OP)]):<24}| {res([pos(l, {a['tecnica']}, True) for l, a in zip(op, OP)]):<22}| {res([pos(l, set(c['esperado'])) for l, c in zip(bb, B)])}", flush=True)
