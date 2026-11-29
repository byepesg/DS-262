#!/usr/bin/env python3
"""Diagnostico: ¿por que AnnoCTR sale tan bajo? Fila a fila (cada anotacion de tecnica), separando CE (mencion explicita) de CI (implicita), con tres formas de consulta
(oracion completa / solo el fragmento anotado / ventana corta), metricas exacta, padre-hijo y familia, y ejemplos de fallos. Modelo q-4b-enr. C NO se toca."""
import glob, json, re, sys
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
R = Path(__file__).parent.parent; sys.path.insert(0, str(R / "colab"))
from modal_lora import app, embeber
ents = json.load(open(R / "colab/bundle_q/ents.json")); ix = {e: i for i, e in enumerate(ents)}; fam = lambda e: e.split(".")[0]  # noqa: E731
nm = {}
for o in json.load(open(R / "data/raw/enterprise-attack-20.1.json"))["objects"]:
    if o.get("type") == "attack-pattern":
        for r in o.get("external_references", []):
            if r.get("source_name") == "mitre-attack": nm[r["external_id"]] = o["name"]
filas = []
for f in glob.glob(str(R / "data/externo/anno-ctr-lrec-coling-2024/AnnoCTR/linking_mitre_only/*.jsonl")):
    if re.search(r"_w_|_con", f): continue
    for l in open(f):
        if not l.strip(): continue
        r = json.loads(l)
        if r.get("entity_type") != "TECHNIQUE": continue
        m = re.search(r"/techniques/(T\d{4})(?:/(\d{3}))?", str(r.get("label_link", "")))
        if not m: continue
        tid = m.group(1) + ("." + m.group(2) if m.group(2) else "")
        if tid not in ix: continue
        filas.append({"lab": tid, "cls": r["entity_class"], "mencion": r["mention"], "oracion": " ".join((r["sentence_left"] + " " + r["mention"] + " " + r["sentence_right"]).split()),
                      "ventana": " ".join((r["context_left"] + " " + r["mention"] + " " + r["context_right"]).split()), "doc": r["document"]})
vistos = set(); F = []
for r in filas:
    k = (r["lab"], r["oracion"])
    if k in vistos: continue
    vistos.add(k); F.append(r)
print(f"filas de tecnica unicas (etiqueta, oracion): {len(F)} | CE explicitas {sum(r['cls']=='CE' for r in F)} | CI implicitas {sum(r['cls']=='CI' for r in F)} | tecnicas {len({r['lab'] for r in F})}", flush=True)
INS = "Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
E_ = np.load(R / "data/ft/q-4b-enr/E_enr.npy"); lab = np.array([ix[r["lab"]] for r in F]); cls = np.array([r["cls"] for r in F])
def acep(l): return {ents[l], fam(ents[l])} | {e for e in ents if e.startswith(ents[l] + ".")}
def metr(Q, mask):
    o = np.argsort(-(Q[mask] @ E_.T), axis=1)[:, :10]; L = lab[mask]
    t1 = np.mean([o[k, 0] == L[k] for k in range(len(L))]); t10 = np.mean([L[k] in o[k] for k in range(len(L))])
    ph = np.mean([any(ents[j] in acep(L[k]) for j in o[k]) for k in range(len(L))]); fa = np.mean([any(fam(ents[j]) == fam(ents[L[k]]) for j in o[k]) for k in range(len(L))])
    return f"top-10 {t10*100:5.1f}% | padre/hijo {ph*100:5.1f}% | familia {fa*100:5.1f}% | top-1 {t1*100:5.1f}%  (n={len(L)})"
Qs = {}
with app.run():
    for v in ("oracion", "mencion", "ventana"):
        T = [r[v] for r in F]; Qs[v] = np.concatenate([np.array(embeber.remote("q-4b-enr", T[i:i + 1000], INS), dtype=np.float32) for i in range(0, len(T), 1000)])
np.save(R / "data/ft/q-4b-enr/Q_annoctr_oracion.npy", Qs["oracion"])
todos = np.ones(len(F), bool)
for v in Qs:
    print(f"\n== consulta = {v}")
    for nombre, mk in (("todas", todos), ("CE (mencion explicita)", cls == "CE"), ("CI (concepto implicito)", cls == "CI")): print(f"   {nombre:<26} {metr(Qs[v], mk)}", flush=True)
# por frecuencia de etiqueta y fallos de ejemplo
o = np.argsort(-(Qs["oracion"] @ E_.T), axis=1)[:, :10]; hit = np.array([lab[k] in o[k] for k in range(len(F))]); c = Counter(r["lab"] for r in F)
print("\ntecnicas mas frecuentes del examen (n, top-10 con la oracion):")
for t, n in c.most_common(8):
    s = np.array([r["lab"] == t for r in F]); print(f"   {t} {nm[t][:36]:<36} n={n:>4}  top-10 {hit[s].mean()*100:5.1f}%")
print("\nejemplos de fallos (oracion -> etiqueta humana | lo que puso el sistema):")
rng = np.random.default_rng(3)
for k in rng.choice(np.where(~hit)[0], 7, replace=False): print(f"  [{F[k]['cls']}] fragmento: «{F[k]['mencion'][:60]}» | etiqueta: {F[k]['lab']} {nm[F[k]['lab']][:28]} | sistema: " + ", ".join(f"{ents[j]} {nm[ents[j]][:18]}" for j in o[k][:3]))
