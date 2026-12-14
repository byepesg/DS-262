#!/usr/bin/env python3
"""Construye conjuntos de evaluacion INDEPENDIENTES a partir de reglas Sigma (SigmaHQ).

Por que Sigma: cada regla trae un titulo (como una alerta) y etiquetas attack.tXXXX puestas por la comunidad,
no por nosotros. Asi la "respuesta correcta" no la decidimos nosotros mirando los resultados.
Reglas: solo las que tienen EXACTAMENTE una tecnica etiquetada, existente y vigente en nuestra coleccion,
estado stable/test, y a lo mas una regla por tecnica (para que una tecnica no domine la medicion).
Semilla fija -> reproducible. 80 casos: 40 para ajustar (B) y 40 congelados (C) que se miran una sola vez.
Los datos de Sigma son externos y no confiables: se parsean con yaml.safe_load.
"""
import json
import random
import re
import sys
from pathlib import Path

import yaml

RAIZ = Path(__file__).parent.parent
SEMILLA = 7
tecnicas = {json.loads(l)["entity_id"] for l in (RAIZ / "data" / "chunks_attack.jsonl").read_text().splitlines()
            if json.loads(l)["tipo"] == "Technique"}
TAG = re.compile(r"^attack\.(t\d{4}(?:\.\d{3})?)$")

cand = {}
for f in sorted((RAIZ / "data" / "raw" / "sigma-src" / "rules").rglob("*.yml")):
    try:
        r = yaml.safe_load(f.read_text())
    except Exception:
        continue
    if not isinstance(r, dict) or r.get("status") not in ("stable", "test"):
        continue
    ts = [m.group(1).upper() for t in (r.get("tags") or []) if isinstance(t, str) and (m := TAG.match(t))]
    if len(set(ts)) != 1 or ts[0] not in tecnicas or not r.get("title"):
        continue
    cand.setdefault(ts[0], []).append({"consulta": str(r["title"]).strip(), "esperado": [ts[0]],
                                       "sigma_id": str(r.get("id", "")), "archivo": str(f.relative_to(RAIZ / "data/raw/sigma-src"))})

rnd = random.Random(SEMILLA)
unicos = [rnd.choice(v) for _, v in sorted(cand.items())]
rnd.shuffle(unicos)
sel = unicos[:80]
(RAIZ / "tests" / "casos_sigma_B.json").write_text(json.dumps(sel[:40], ensure_ascii=False, indent=1))
(RAIZ / "tests" / "casos_sigma_C_congelado.json").write_text(json.dumps(sel[40:], ensure_ascii=False, indent=1))
print(f"tecnicas candidatas: {len(cand)} | elegidos: {len(sel)} (B=40, C=40)")
for c in sel[:6]:
    print(" ", c["esperado"][0], "<-", c["consulta"])
