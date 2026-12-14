#!/usr/bin/env python3
"""Aplica docs/CRITERIO_AUDITORIA_B.md. Uso: auditoria_aplicar.py [B|C]. Paso A (este script, sin tocar al sistema): construye tests/auditoria_B.json con el conjunto de etiquetas aceptadas por caso.
Reglas: (1) etiqueta Sigma; (2) padre<->hija; (3) otras etiquetas attack.t#### de la regla; (4) mismo nombre en ATT&CK; (5) principal(es) del juez de Gemini,
salvo tecnicas genericas T1059.* (ver nota en el criterio); (6) casos ambiguos: el juez NO agrega nada y se marca ambiguo.
Decisiones manuales de adjudicacion (Claude, por delegacion de Miguel; sin mirar la salida del sistema) en AMBIGUOS."""
import json, re, sys
from pathlib import Path
import yaml
R = Path(__file__).parent.parent
CONJ = sys.argv[1] if len(sys.argv) > 1 else "B"
B = json.loads((R / ("tests/casos_sigma_B.json" if CONJ == "B" else "tests/casos_sigma_C_congelado.json")).read_text()); J = json.loads((R / f"tests/auditoria_{CONJ}_juez.json").read_text())
AMBIGUOS = {  # sigma_id por consulta -> motivo (decidido leyendo regla + descripcion ATT&CK)
    "PUA - Crassus Execution": "herramienta de descubrimiento de escalada; ni T1590.001 (reconocimiento previo) ni T1068 (explotacion) encajan con claridad",
    "Suspicious Git Clone": "git clone de repositorios con palabras de exploit; T1593.003 (reconocimiento) y T1204.002 (ejecucion por usuario) son ambas dudosas",
}
nm, ids_vivos = {}, set()
for o in json.loads((R / "data/raw/enterprise-attack-20.1.json").read_text())["objects"]:
    if o.get("type") == "attack-pattern" and not o.get("revoked") and not o.get("x_mitre_deprecated"):
        for r in o.get("external_references", []):
            if r.get("source_name") == "mitre-attack": nm[r["external_id"]] = o["name"]
por_nombre = {}
for k, v in nm.items(): por_nombre.setdefault(v, set()).add(k)
padre = lambda e: e.split(".")[0]  # noqa: E731
out = {}
for c in B:
    S = set(c["esperado"]); acept = {e: "1 etiqueta Sigma" for e in S}
    regla = yaml.safe_load((R / "data/raw/sigma-src" / c["archivo"]).read_text())
    for t in regla.get("tags") or []:
        m = re.fullmatch(r"attack\.(t\d{4}(?:\.\d{3})?)", str(t).lower())
        if m and m.group(1).upper() in nm: acept.setdefault(m.group(1).upper(), "3 otra etiqueta de la regla")
    for e in list(acept):
        if "." in e: acept.setdefault(padre(e), "2 padre de " + e)
        else: [acept.setdefault(k, "2 hija de " + e) for k in nm if k.startswith(e + ".")]
        for k in por_nombre.get(nm.get(e), ()): acept.setdefault(k, "4 mismo nombre que " + e)
    j = J[c["sigma_id"]]["juez"]
    if CONJ == "C" and j.get("ambiguo"): AMBIGUOS[c["consulta"]] = "marcado ambiguo por el juez Gemini (aplicado mecanicamente en C, sin adjudicacion manual)"
    amb = c["consulta"] in AMBIGUOS
    if not amb:
        for p in j.get("principal", []):
            if p.startswith("T1059") and not any(s.startswith("T1059") for s in S): continue
            acept.setdefault(p, "5 principal del juez (Gemini)")
    out[c["sigma_id"]] = {"consulta": c["consulta"], "sigma": sorted(S), "aceptadas": acept, "ambiguo": AMBIGUOS.get(c["consulta"]),
                          "juez_principal": j.get("principal"), "juez_justificacion": j.get("justificacion")}
(R / f"tests/auditoria_{CONJ}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
print("casos:", len(out), "| ambiguos:", sum(bool(v["ambiguo"]) for v in out.values()), "| casos con etiquetas extra (regla 5):", sum(any(x.startswith("5") for x in v["aceptadas"].values()) for v in out.values()))
