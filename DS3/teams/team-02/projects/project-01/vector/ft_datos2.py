#!/usr/bin/env python3
"""Datos de entrenamiento v2: amplia data/ft/train.jsonl (Sigma + 6 ejemplos ATT&CK por tecnica) con
  - hasta 15 ejemplos de procedimiento de ATT&CK por tecnica (antes 6),
  - ejemplos de GRUPOS (intrusion-set usa tecnica; hasta 6 por tecnica),
  - tests de Atomic Red Team (nombre del test y nombre + primera frase de la descripcion), licencia MIT, repositorio oficial.
Mismas exclusiones: nada de A, B ni C (titulo normalizado). Negativos dificiles minados con el modelo base, sin la familia de la tecnica.
Uso: .venv/bin/python -I vector/ft_datos2.py"""
import glob
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).parent))
from expansion import _cargar as cargar_expansion, limpiar  # noqa: E402

RAIZ = Path(__file__).parent.parent
rnd = random.Random(7)
BASE = "intfloat/multilingual-e5-base"
chunks = [json.loads(l) for l in (RAIZ / "data" / "chunks_attack.jsonl").read_text().splitlines()]
tec = [c for c in chunks if c["tipo"] == "Technique"]
D = np.load(RAIZ / "data" / "emb_local" / (BASE.replace("/", "__") + "_docs.npy"))
primero = {}
for i, c in enumerate(tec):
    primero.setdefault(c["entity_id"], i)
ents = list(primero)
texto_doc = {e: tec[primero[e]]["texto"] for e in ents}
E_ = D[[primero[e] for e in ents]]
norm = lambda t: re.sub(r"\W+", " ", t.lower()).strip()  # noqa: E731
excluir = set()
for f in ("casos_sigma_B.json", "casos_sigma_C_congelado.json", "casos_busqueda.json"):
    excluir |= {norm(c["consulta"]) for c in json.loads((RAIZ / "tests" / f).read_text())}

previo = [json.loads(l) for l in (RAIZ / "data" / "ft" / "train.jsonl").read_text().splitlines()]
vistos = {norm(r["anchor"]) for r in previo}
nuevos = []                                          # (anchor, tecnica, origen)


def agregar(a, e, o):
    a = a.strip()[:600]
    if e in primero and len(a.split()) >= 3 and norm(a) not in excluir and norm(a) not in vistos:
        vistos.add(norm(a)); nuevos.append((a, e, o))


# 1) mas ejemplos de procedimiento de ATT&CK
for eid, textos in cargar_expansion()["proc"].items():
    t = [x for x in dict.fromkeys(textos) if len(x.split()) >= 6]
    rnd.shuffle(t)
    for x in t[:15]:
        agregar(x, eid, "attack_procedimiento")

# 2) ejemplos de grupos
stix = json.loads((RAIZ / "data" / "raw" / "enterprise-attack-20.1.json").read_text())["objects"]
por_id = {o["id"]: o for o in stix}
tid = {o["id"]: next((r["external_id"] for r in o.get("external_references", []) if r.get("source_name") == "mitre-attack"), None)
       for o in stix if o["type"] == "attack-pattern"}
porgrp = {}
for r in stix:
    if r["type"] == "relationship" and r["relationship_type"] == "uses" and not r.get("revoked") and r["target_ref"] in tid:
        s = por_id.get(r["source_ref"])
        if s and s["type"] == "intrusion-set" and not s.get("revoked") and not s.get("x_mitre_deprecated") and r.get("description"):
            porgrp.setdefault(tid[r["target_ref"]], []).append(limpiar(r["description"]))
for e, textos in porgrp.items():
    t = [x for x in dict.fromkeys(textos) if len(x.split()) >= 6]
    rnd.shuffle(t)
    for x in t[:6]:
        agregar(x, e, "attack_grupo")

# 3) Atomic Red Team
for f in sorted(glob.glob(str(RAIZ / "data" / "raw" / "atomic-src" / "atomics" / "T*" / "T*.yaml"))):
    try:
        d = yaml.safe_load(open(f))
    except Exception:
        continue
    e = str(d.get("attack_technique", "")).upper()
    for t in d.get("atomic_tests", []) or []:
        nombre = str(t.get("name", "")).strip()
        agregar(nombre, e, "atomic")
        pri = str(t.get("description") or "").strip().split(". ")[0].replace("\n", " ")
        if len(pri.split()) >= 5:
            agregar(f"{nombre}. {pri}", e, "atomic")
print("nuevos ejemplos:", dict(Counter(o for *_, o in nuevos)), "| previos:", len(previo))

# negativos dificiles (modelo base, GPU si hay)
import torch  # noqa: E402
from sentence_transformers import SentenceTransformer  # noqa: E402
dev = "cuda" if torch.cuda.is_available() else "cpu"
m = SentenceTransformer(BASE, device=dev)
Q = m.encode(["query: " + a for a, *_ in nuevos], batch_size=128, normalize_embeddings=True, show_progress_bar=False)
S = Q @ E_.T
fam = lambda e: e.split(".")[0]  # noqa: E731
salida = list(previo)
for (a, e, o), s in zip(nuevos, S):
    cand = [ents[j] for j in np.argsort(-s)[:25] if fam(ents[j]) != fam(e)][:10]
    if cand:
        n = rnd.choice(cand)
        salida.append({"anchor": a, "positive": texto_doc[e], "negative": texto_doc[n], "tecnica": e, "negativa": n, "origen": o})
rnd.shuffle(salida)
with (RAIZ / "data" / "ft" / "train2.jsonl").open("w") as f:
    for r in salida:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(f"TOTAL train2: {len(salida)} | tecnicas distintas: {len({r['tecnica'] for r in salida})} | por origen: {dict(Counter(r['origen'] for r in salida))}")
