#!/usr/bin/env python3
"""E46: examen HUMANO INDEPENDIENTE: AnnoCTR (CC-BY-SA 4.0, solo para evaluar, no se entrena con el). Filas con entity_type TECHNIQUE; consulta = oracion que contiene el fragmento anotado; etiqueta(s) = tecnica(s) del label_link.
Una oracion con varias tecnicas es multi-etiqueta (acierto si alguna esta). Anti-fuga: se quitan oraciones con >=0.5 de 5-gramas en comun con el entrenamiento de informes. IC por documento y por tecnica. C NO se toca.
Uso: MODELO=Qwen/Qwen3-Embedding-4B .venv/bin/python -I vector/exp_annoctr.py q-4b-enr q-4b-fuerte q-4b-reportes"""
import glob, json, re, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
R = Path(__file__).parent.parent; sys.path.insert(0, str(R / "colab"))
ents = json.load(open(R / "colab/bundle_q/ents.json")); ix = {e: i for i, e in enumerate(ents)}
def ngr(t, n=5):
    w = re.findall(r"\w+", t.lower()); return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}
TR = [json.loads(l)["anchor"] for l in open(R / "colab/bundle_q/train_reportes.jsonl")]; G = set().union(*(ngr(t) for t in TR))
filas = defaultdict(lambda: {"labs": set(), "docs": set()}); sin_id = 0; total = 0; malas = 0
for f in glob.glob(str(R / "data/externo/anno-ctr-lrec-coling-2024/AnnoCTR/linking_mitre_only/*.jsonl")):
    if re.search(r"_w_|_con", f): continue                          # solo train/dev/test, sin variantes con negativos/contexto
    for l in open(f):
        if not l.strip(): continue
        try: r = json.loads(l)
        except Exception: malas += 1; continue
        if r.get("entity_type") != "TECHNIQUE": continue
        m = re.search(r"/techniques/(T\d{4})(?:/(\d{3}))?", str(r.get("label_link", "")))
        if not m: continue
        total += 1; tid = m.group(1) + ("." + m.group(2) if m.group(2) else "")
        if tid not in ix: sin_id += 1; continue
        q = " ".join((r["sentence_left"] + " " + r["mention"] + " " + r["sentence_right"]).split())
        if len(q.split()) < 5: continue
        filas[q]["labs"].add(tid); filas[q]["docs"].add(r["document"])
Q_, fuga = [], 0
for q, v in filas.items():
    g = ngr(q)
    if g and len(g & G) / len(g) >= 0.5: fuga += 1; continue
    Q_.append((q, sorted(v["labs"]), sorted(v["docs"])[0]))
print(f"AnnoCTR: lineas no validas ignoradas: {malas} | {total} filas de tecnica | ID inexistente en v20.1: {sin_id} | oraciones unicas {len(filas)} | quitadas por solape con el entrenamiento: {fuga} | EXAMEN: {len(Q_)} oraciones, {len({l for _, ls, _ in Q_ for l in ls})} tecnicas, {len({d for *_, d in Q_})} documentos", flush=True)
json.dump([{"consulta": q, "etiquetas": ls, "doc": d} for q, ls, d in Q_], open(R / "data/externo/annoctr_examen.json", "w"), ensure_ascii=False)
from modal_lora import app, embeber
INS = "Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
T = [q for q, *_ in Q_]; labs = [set(ix[l] for l in ls) for _, ls, _ in Q_]; docs = np.array([d for *_, d in Q_]); tecs = np.array(["|".join(ls) for _, ls, _ in Q_])
D = np.load(R / "data/ft/q-4b-enr/E_enr.npy")
def ic(v, grupos, B=2000, rng=np.random.default_rng(7)):
    u = np.unique(grupos); idx = {g: np.where(grupos == g)[0] for g in u}; m = [np.concatenate([v[idx[x]] for x in rng.choice(u, len(u))]).mean() for _ in range(B)]
    return f"{v.mean()*100:5.1f}% [{np.percentile(m, 2.5)*100:4.1f}-{np.percentile(m, 97.5)*100:4.1f}]"
print(f"\n{'modelo':<16}| {'top-10 [IC por documento]':<26}| {'top-1 [IC por documento]':<26}| top-10 IC por tecnica", flush=True)
for nombre in sys.argv[1:]:
    E = np.load(R / f"data/ft/{nombre}/E_enr.npy")
    with app.run(): Qm = np.concatenate([np.array(embeber.remote(nombre, T[i:i + 1000], INS), dtype=np.float32) for i in range(0, len(T), 1000)])
    o = np.argsort(-(Qm @ E.T), axis=1)[:, :10]
    h1 = np.array([o[k, 0] in labs[k] for k in range(len(T))], float); h10 = np.array([len(set(o[k]) & labs[k]) > 0 for k in range(len(T))], float)
    print(f"{nombre:<16}| {ic(h10, docs):<26}| {ic(h1, docs):<26}| {ic(h10, tecs)}", flush=True)
