#!/usr/bin/env python3
"""Datos de entrenamiento desde Splunk Security Content (Apache-2.0, humanos): detecciones con UNA tecnica valida en v20.1 (sin 'deprecated').
Por deteccion: (a) el nombre y (b) la primera frase de la descripcion sin la muletilla 'The following analytic ...'. Anti-fuga: se quitan los textos con >=0.5 de 5-gramas en comun con las frases de TRAM2
(examen externo). Salida: data/externo/splunk_en.jsonl  {anchor, tecnica, origen}. Uso: .venv/bin/python -I vector/construir_splunk.py"""
import glob, json, re
from pathlib import Path
import yaml
R = Path(__file__).parent.parent; V = set(json.load(open(R / "colab/bundle_q/ents.json")))
tram = [x["text"] for x in json.loads((R / "data/externo/tram_repo/data/tram2-data/single_label.json").read_text())] + [x["sentence"] for x in json.loads((R / "data/externo/tram_repo/data/tram2-data/multi_label.json").read_text())]
def ngr(t, n=5):
    w = re.findall(r"\w+", t.lower()); return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}
G = set().union(*(ngr(t) for t in tram))
muletilla = re.compile(r"^(the following (hunting )?analytic|this (hunting )?(analytic|detection|search|rule))\s+(is designed to |is used to |will |can )?(detects?|identif(y|ies)|monitors?|looks? for|searches? for|leverages?|utilizes?|uses?|analy[sz]es?|checks?|flags?|alerts?)\s*(on |for |the )?", re.I)
filas, descartadas = [], 0
for f in sorted(glob.glob(str(R / "data/externo/splunk_sc/detections/**/*.yml"), recursive=True)):
    if "/deprecated/" in f: continue
    try: d = yaml.safe_load(open(f))
    except Exception: continue
    ids = [i for i in (d.get("mitre_attack_id") or []) if i in V]
    if len(ids) != 1 or not d.get("name"): continue
    desc = " ".join(str(d.get("description", "")).split()); prim = re.split(r"(?<=[.!?])\s", desc)[0] if desc else ""
    prim = muletilla.sub("", prim).strip(" .")
    prim = " ".join(prim.split()[:40])
    for t, orig in ((d["name"].strip(), "splunk_nombre"), (prim, "splunk_descripcion")):
        if len(t.split()) < 3: continue
        g = ngr(t)
        if g and len(g & G) / len(g) >= 0.5: descartadas += 1; continue
        filas.append({"anchor": t, "tecnica": ids[0], "origen": orig})
with open(R / "data/externo/splunk_en.jsonl", "w") as f:
    for r in filas: f.write(json.dumps(r, ensure_ascii=False) + "\n")
from collections import Counter
print(f"ejemplos: {len(filas)} | {dict(Counter(r['origen'] for r in filas))} | tecnicas distintas: {len({r['tecnica'] for r in filas})} | quitadas por solape con TRAM: {descartadas}")
for r in filas[:4]: print(" -", r["origen"], "|", r["tecnica"], "|", r["anchor"][:110])
