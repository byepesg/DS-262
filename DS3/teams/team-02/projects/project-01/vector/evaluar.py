#!/usr/bin/env python3
"""Compara la busqueda directa contra la busqueda con reescritura previa (Gemini) sobre tests/casos_busqueda.json."""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from buscar import buscar  # noqa: E402
from reescribir import predecir_tacticas, reescribir  # noqa: E402

casos = json.loads((Path(__file__).parent.parent / "tests" / "casos_busqueda.json").read_text())


def puesto(q, esperado, tacticas=None):
    ids = [h["entity_id"] for h in buscar(q, 10, "Technique", tacticas=tacticas)]
    pos = [ids.index(e) + 1 for e in esperado if e in ids]
    return min(pos) if pos else None


def fmt(p):
    return f"{p:>2}" if p else " -"


print(f"{'#':<3}{'directa':>8}{'reescrita':>11}{'jerarq.':>9}  consulta -> tacticas predichas")
tot = {"d": [], "r": [], "j": []}
for i, c in enumerate(casos, 1):
    q = c["consulta"]
    re_q = reescribir(q) if len(q.split()) > 1 else q       # un id suelto no se reescribe
    tac = predecir_tacticas(q) if len(q.split()) > 1 else []   # un id suelto no necesita tactica
    d, r = puesto(q, c["esperado"]), puesto(re_q, c["esperado"])
    j = puesto(q, c["esperado"], tac or None)
    tot["d"].append(d); tot["r"].append(r); tot["j"].append(j)
    print(f"{i:<3}{fmt(d):>8}{fmt(r):>11}{fmt(j):>9}  {q[:44]} -> {','.join(tac) or '(sin filtro)'}")
    time.sleep(1)
for k, n in (("d", "directa"), ("r", "reescrita"), ("j", "jerarquica")):
    v = tot[k]
    print(f"{n:>9}: top1={sum(1 for x in v if x == 1)}/{len(v)}  top3={sum(1 for x in v if x and x <= 3)}/{len(v)}  "
          f"top10={sum(1 for x in v if x)}/{len(v)}")
