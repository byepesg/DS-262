#!/usr/bin/env python3
"""Texto ENRIQUECIDO por tecnica (lado documento): nombre + descripcion oficial (150 palabras) + tacticas + plataformas + hasta 5 ejemplos de procedimiento
(herramienta + que hace, 28 palabras c/u) + 1 analitico de deteccion (60 palabras). Solo datos de ATT&CK; nada de A/B/C ni de examen.
Salida: colab/bundle_q/docs_enr.json {entity_id: texto}. Uso: .venv/bin/python -I vector/construir_docs_enriquecidos.py"""
import ast, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from expansion import _cargar
R = Path(__file__).parent.parent
stix = json.loads((R / "data/raw/enterprise-attack-20.1.json").read_text())["objects"]
plat = {}
for o in stix:
    if o["type"] == "attack-pattern" and not o.get("revoked") and not o.get("x_mitre_deprecated"):
        for r in o.get("external_references", []):
            if r.get("source_name") == "mitre-attack": plat[r["external_id"]] = o.get("x_mitre_platforms", [])
chunks = [json.loads(l) for l in (R / "data/chunks_attack.jsonl").read_text().splitlines()]
tec = [c for c in chunks if c["tipo"] == "Technique"]
frag = {}
for c in tec: frag.setdefault(c["entity_id"], []).append(c)
ents = json.load(open(R / "colab/bundle_q/ents.json")); C = _cargar()
cortar = lambda t, n: " ".join(t.split()[:n])  # noqa: E731
out = {}
for e in ents:
    f = sorted(frag[e], key=lambda c: int(c["n_fragmento"])); p = [cortar(x, 28) for x in C["proc"].get(e, [])[:5]]; d = C["det"].get(e, [])
    try: tac = ", ".join(ast.literal_eval(f[0].get("tacticas", "[]")))
    except Exception: tac = ""
    partes = [cortar(f[0]["texto"], 150)]
    if tac: partes.append(f"Tactics: {tac}.")
    if plat.get(e): partes.append(f"Platforms: {', '.join(plat[e])}.")
    if p: partes.append("Procedure examples: " + " | ".join(p))
    if d: partes.append("Detection: " + cortar(d[0], 60))
    out[e] = " ".join(partes)
json.dump(out, open(R / "colab/bundle_q/docs_enr.json", "w"), ensure_ascii=False)
L = sorted(len(t.split()) for t in out.values())
print(f"{len(out)} documentos enriquecidos | palabras mediana {L[len(L)//2]}, p90 {L[int(len(L)*.9)]}, max {L[-1]} | con ejemplos de procedimiento: {sum('Procedure' in t for t in out.values())} | con deteccion: {sum('Detection' in t for t in out.values())}")
print("\nEjemplo T1055.011:\n", out["T1055.011"][:700])
