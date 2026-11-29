#!/usr/bin/env python3
"""E39: auditoria de etiquetas de los examenes en espanol con jueces CIEGOS independientes (agentes que solo vieron la consulta y la lista de tecnicas).
Reglas (como E18): (1) etiqueta original siempre aceptada; (2) padre<->hijo; (3) principal(es) del juez salvo T1059.* genericas; ambiguos = marcados por el juez, se reportan aparte.
Ademas: 'no respaldada' = ni principal ni alternativas del juez comparten familia con la etiqueta. Se CONGELA el archivo (hash) antes de medir. Mide el buscador 4B (docs enriquecidos), sin correccion.
Uso: .venv/bin/python -I vector/auditar_examen_es.py"""
import hashlib, json
from pathlib import Path
import numpy as np
R = Path(__file__).parent.parent; A = R / "tests/espanol/auditoria"
ents = json.load(open(R / "colab/bundle_q/ents.json")); ix = {e: i for i, e in enumerate(ents)}
fam = lambda e: e.split(".")[0]  # noqa: E731
OP = json.loads((R / "tests/espanol/consultas_operador.json").read_text()); AL = json.loads((R / "tests/espanol/alertas_deepseek.json").read_text())
conj = {"operador": (OP, "juez_operador.json"), "alertas": (AL, "juez_alertas.json")}
res = {}
for nom, (items, fj) in conj.items():
    J = json.loads((A / fj).read_text()); assert len(J) == 120 and [x["i"] for x in J] == list(range(120)), f"{fj} mal formado"
    bad = [x["i"] for x in J if any(t not in ix for t in x["principal"] + x["alternativas"]) or not x["principal"]]
    out = []; ac = {"exacto": 0, "familia": 0, "no_respaldada": 0, "ambiguo": 0}
    for it, j in zip(items, J):
        lab = it["tecnica"]; sp, sa = set(j["principal"]), set(j["alternativas"])
        if lab in sp: ac["exacto"] += 1
        elif any(fam(lab) == fam(t) for t in sp | sa): ac["familia"] += 1
        else: ac["no_respaldada"] += 1
        ac["ambiguo"] += bool(j["ambiguo"])
        acept = {lab} | {fam(lab)} | {e for e in ents if e.startswith(lab + ".")}
        for p in j["principal"]:
            if p.startswith("T1059") and not lab.startswith("T1059"): continue
            acept.add(p)
        out.append({"i": j["i"], "etiqueta": lab, "juez_principal": j["principal"], "juez_alternativas": j["alternativas"], "ambiguo": bool(j["ambiguo"]),
                    "respaldo": "exacto" if lab in sp else ("familia" if any(fam(lab) == fam(t) for t in sp | sa) else "no_respaldada"),
                    "aceptadas": sorted(a for a in acept if a in ix), "juez_justificacion": j["justificacion"]})
    f = A / f"auditoria_{nom}.json"; f.write_text(json.dumps(out, ensure_ascii=False, indent=1)); h = hashlib.sha256(f.read_bytes()).hexdigest()
    print(f"{nom}: ids invalidos {bad} | etiqueta == principal del juez: {ac['exacto']} | misma familia en principal/alternativas: {ac['familia']} | NO respaldada: {ac['no_respaldada']} | ambiguos (juez): {ac['ambiguo']} | sha256 {h[:16]}…")
    res[nom] = out
D = np.load(R / "data/ft/q-4b-enr/E_enr.npy"); Q = np.load(R / "data/ft/q-4b-enr/Q_examen.npy")
print("\\nMedicion (4B LoRA, docs enriquecidos, sin correccion de hubness), tras congelar las etiquetas. top-10 / top-1:")
for nom, q in (("operador", Q[:120]), ("alertas", Q[120:])):
    o = np.argsort(-(q @ D.T), axis=1); out = res[nom]
    def tasa(sel, f_acep):
        hits10 = hits1 = 0
        for k in sel:
            top = [ents[j] for j in o[k][:10]]; a = f_acep(out[k]); hits10 += any(t in a for t in top); hits1 += top[0] in a
        return hits10 / len(sel) * 100, hits1 / len(sel) * 100
    todos = range(120); sin_amb = [k for k in todos if not out[k]["ambiguo"]]; resp = [k for k in todos if out[k]["respaldo"] != "no_respaldada"]; ambos = [k for k in sin_amb if out[k]["respaldo"] != "no_respaldada"]
    cr = lambda r: {r["etiqueta"]}  # noqa: E731
    au = lambda r: set(r["aceptadas"])  # noqa: E731
    print(f"  {nom.upper()}")
    for t, sel, fa in (("CRUDA (etiqueta original)", todos, cr), ("AUDITADA (etiqueta + padre/hijo + principal del juez)", todos, au), ("AUDITADA sin ambiguos (n=%d)" % len(sin_amb), sin_amb, au), ("AUDITADA solo etiquetas respaldadas por el juez (n=%d)" % len(resp), resp, au), ("AUDITADA respaldadas y no ambiguas (n=%d)" % len(ambos), ambos, au)):
        a, b = tasa(sel, fa); print(f"    {t:<62} top-10 {a:5.1f}% | top-1 {b:5.1f}%")
