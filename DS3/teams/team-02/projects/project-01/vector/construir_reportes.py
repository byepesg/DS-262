#!/usr/bin/env python3
"""Datos tipo INFORME (humanos, ATT&CK + TRAM-dev) para entrenar el 4B:
 (a) TODOS los ejemplos de procedimiento de ATT&CK 20.1 (relaciones 'uses' de malware, herramientas, grupos y campañas -> tecnica), limpios, 6-60 palabras;
 (b) las frases de TRAM2 de los informes DEV (la mitad de los informes elegida con la semilla 11, la misma de E42); los informes TEST NO se tocan.
Anti-fuga: se quita todo texto con >=0.5 de 5-gramas en comun con CUALQUIER frase de TRAM2 (dev o test) en (a); (b) solo usa DEV.
Salida: colab/bundle_q/train_reportes.jsonl (EN 4094 + operador x2 + procedimientos + TRAM-dev). Uso: .venv/bin/python -I vector/construir_reportes.py"""
import glob, json, re, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
from expansion import limpiar
R = Path(__file__).parent.parent
ents = json.load(open(R / "colab/bundle_q/ents.json")); V = set(ents)
sl = json.loads((R / "data/externo/tram_repo/data/tram2-data/single_label.json").read_text()); ml = json.loads((R / "data/externo/tram_repo/data/tram2-data/multi_label.json").read_text())
tram_todo = [x["text"] for x in sl] + [x["sentence"] for x in ml]
def ngr(t, n=5):
    w = re.findall(r"\w+", t.lower()); return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}
G_tram = set().union(*(ngr(t) for t in tram_todo))
# split por informe IDENTICO al de E42 (mismos filtros que exp_tram.py)
norm = lambda t: re.sub(r"\s+", " ", t.lower()).strip()  # noqa: E731
corpus = [r["anchor"] for r in map(json.loads, open(R / "data/ft/train.jsonl"))]
from expansion import _cargar
G_ent = set().union(*(ngr(t) for t in corpus + [s for l in _cargar()["proc"].values() for s in l]))
vistos, filas, docs = set(), [], []
for x in sl:
    t = norm(x["text"])
    if t in vistos: continue
    vistos.add(t)
    if x["label"] not in V: continue
    g = ngr(x["text"])
    if g and len(g & G_ent) / len(g) >= 0.5: continue
    filas.append((x["text"], x["label"])); docs.append(x["doc_title"])
inf = np.array(sorted(set(docs))); rng = np.random.default_rng(11); rng.shuffle(inf); dev_inf = set(inf[: len(inf) // 2])
tram_dev = [(t, l) for (t, l), d in zip(filas, docs) if d in dev_inf]
print(f"TRAM: {len(filas)} frases | DEV (entrenamiento) {len(tram_dev)} en {len(dev_inf)} informes | TEST reservado {len(filas) - len(tram_dev)}")
# (a) procedimientos de ATT&CK
stix = json.load(open(R / "data/raw/enterprise-attack-20.1.json"))["objects"]; by = {o["id"]: o for o in stix}
tec = {o["id"]: next((r["external_id"] for r in o.get("external_references", []) if r.get("source_name") == "mitre-attack"), None) for o in stix if o["type"] == "attack-pattern"}
vivo = lambda o: o and not o.get("revoked") and not o.get("x_mitre_deprecated")  # noqa: E731
ya = {norm(t) for t in corpus}; procs, descartes, dup = [], 0, 0
for r in stix:
    if r["type"] != "relationship" or r["relationship_type"] != "uses" or r.get("revoked"): continue
    s, d = by.get(r["source_ref"]), by.get(r["target_ref"])
    if not s or not d or d["type"] != "attack-pattern" or not vivo(s) or not vivo(d) or tec.get(d["id"]) not in V: continue
    txt = " ".join(limpiar(r.get("description", "")).split()); w = txt.split()
    if len(w) < 6: continue
    txt = " ".join(w[:60]); n = norm(txt)
    if n in ya: dup += 1; continue
    g = ngr(txt)
    if g and len(g & G_tram) / len(g) >= 0.5: descartes += 1; continue
    ya.add(n); procs.append({"anchor": txt, "tecnica": tec[d["id"]]})
print(f"procedimientos ATT&CK: {len(procs)} usables | ya estaban en train.jsonl: {dup} | quitados por solape con TRAM: {descartes}")
en = [json.loads(l) for l in open(R / "data/ft/train.jsonl")]
op = [x for f in sorted(glob.glob(str(R / "tests/espanol/entrenamiento/lote_*.json"))) for x in json.load(open(f))]
ev = {t["id"] for f in ("tecnicas_objetivo", "tecnicas_operador") for t in json.load(open(R / f"tests/espanol/{f}.json"))}; assert not ({x["tecnica"] for x in op} & ev)
rows = [{"anchor": r["anchor"], "tecnica": r["tecnica"]} for r in en] + [{"anchor": x["consulta"], "tecnica": x["tecnica"]} for x in op for _ in range(2)] + procs + [{"anchor": t, "tecnica": l} for t, l in tram_dev]
import random; random.Random(7).shuffle(rows)
open(R / "colab/bundle_q/train_reportes.jsonl", "w").write("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")
print(f"TOTAL: {len(rows)} = EN {len(en)} + operador {2*len(op)} + procedimientos {len(procs)} + TRAM-dev {len(tram_dev)}")
json.dump(sorted(dev_inf), open(R / "data/externo/tram_dev_informes.json", "w"), ensure_ascii=False)
