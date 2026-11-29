#!/usr/bin/env python3
"""Datos para afinar (fine-tuning contrastivo) el modelo de embeddings: tripletas (anchor, positivo, negativo dificil).

Positivos (de donde sale cada ejemplo):
  - ejemplos de procedimiento de ATT&CK: "como un malware/herramienta usa una tecnica" -> esa tecnica (max 6 por tecnica,
    para que las tecnicas muy usadas no dominen);
  - reglas Sigma de entrenamiento: titulo -> tecnica etiquetada. EXCLUYE las reglas de los conjuntos B y C (por id y por
    titulo normalizado) para que la evaluacion siga siendo honesta.
Negativos dificiles: tecnicas que el modelo BASE confunde con el ejemplo (puestos 1-10 de su ranking), excluyendo la
tecnica correcta y su familia (T1055 y T1055.012 son "hermanas": podrian ser respuestas validas).
Uso: .venv/bin/python -I vector/ft_datos.py
"""
import json
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).parent))
from expansion import _cargar as cargar_expansion  # noqa: E402

RAIZ = Path(__file__).parent.parent
SEMILLA = 7
MODELO_BASE = "intfloat/multilingual-e5-base"
rnd = random.Random(SEMILLA)

chunks = [json.loads(l) for l in (RAIZ / "data" / "chunks_attack.jsonl").read_text().splitlines()]
tec = [c for c in chunks if c["tipo"] == "Technique"]                 # mismo orden que data/emb_local/*_docs.npy
D = np.load(RAIZ / "data" / "emb_local" / (MODELO_BASE.replace("/", "__") + "_docs.npy"))
primero = {}                                                          # entidad -> indice de su primer fragmento
for i, c in enumerate(tec):
    primero.setdefault(c["entity_id"], i)
ents = list(primero)
texto_doc = {e: tec[primero[e]]["texto"] for e in ents}
E = D[[primero[e] for e in ents]]                                     # matriz entidad x dim


def norm(t: str) -> str:
    return re.sub(r"\W+", " ", t.lower()).strip()


# ---- titulos de B y C (a excluir del entrenamiento)
excluir_ids, excluir_titulos = set(), set()
for f in ("casos_sigma_B.json", "casos_sigma_C_congelado.json", "casos_busqueda.json"):
    for c in json.loads((RAIZ / "tests" / f).read_text()):
        excluir_ids.add(c.get("sigma_id", ""))
        excluir_titulos.add(norm(c["consulta"]))

# ---- positivos 1: ejemplos de procedimiento de ATT&CK
ejemplos = []
for eid, textos in cargar_expansion()["proc"].items():
    if eid not in primero:
        continue
    buenos = [t for t in dict.fromkeys(textos) if len(t.split()) >= 6]
    rnd.shuffle(buenos)
    ejemplos += [(t[:600], eid, "attack_procedimiento") for t in buenos[:6]]

# ---- positivos 2: reglas Sigma de entrenamiento
TAG = re.compile(r"^attack\.(t\d{4}(?:\.\d{3})?)$")
n_sigma_excl = 0
for f in sorted((RAIZ / "data" / "raw" / "sigma-src" / "rules").rglob("*.yml")):
    try:
        r = yaml.safe_load(f.read_text())
    except Exception:
        continue
    if not isinstance(r, dict) or not r.get("title"):
        continue
    ts = {m.group(1).upper() for t in (r.get("tags") or []) if isinstance(t, str) and (m := TAG.match(t))}
    ts = {t for t in ts if t in primero}
    if len(ts) != 1:
        continue
    titulo = str(r["title"]).strip()
    if str(r.get("id", "")) in excluir_ids or norm(titulo) in excluir_titulos:
        n_sigma_excl += 1
        continue
    ejemplos.append((titulo, next(iter(ts)), "sigma_entrenamiento"))

ejemplos = list({(norm(a), e): (a, e, o) for a, e, o in ejemplos}.values())     # sin duplicados
print(f"ejemplos: {Counter(o for *_, o in ejemplos)} | reglas Sigma excluidas por estar en A/B/C: {n_sigma_excl}")

# ---- negativos dificiles minados con el modelo BASE
from sentence_transformers import SentenceTransformer  # noqa: E402
modelo = SentenceTransformer(MODELO_BASE, device="cpu")
Q = modelo.encode(["query: " + a for a, *_ in ejemplos], batch_size=64, normalize_embeddings=True, show_progress_bar=False)
S = Q @ E.T
fam = lambda e: e.split(".")[0]  # noqa: E731
salida, sin_neg = [], 0
for (a, e, o), s in zip(ejemplos, S):
    cand = [ents[j] for j in np.argsort(-s)[:25] if fam(ents[j]) != fam(e)][:10]
    if not cand:
        sin_neg += 1
        continue
    n = rnd.choice(cand)
    salida.append({"anchor": a, "positive": texto_doc[e], "negative": texto_doc[n], "tecnica": e, "negativa": n, "origen": o})
rnd.shuffle(salida)
(RAIZ / "data" / "ft").mkdir(exist_ok=True)
with (RAIZ / "data" / "ft" / "train.jsonl").open("w") as f:
    for r in salida:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(f"tripletas: {len(salida)} (sin negativo valido: {sin_neg}) | tecnicas distintas: {len({r['tecnica'] for r in salida})}")
print("ejemplo:", json.dumps({k: salida[0][k][:90] if isinstance(salida[0][k], str) else salida[0][k] for k in ('anchor', 'tecnica', 'negativa', 'origen')}, ensure_ascii=False))
