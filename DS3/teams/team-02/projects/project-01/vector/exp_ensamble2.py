#!/usr/bin/env python3
"""E49: ensamble por promedio de puntajes de dos 4B con DATOS DE DOMINIOS DISTINTOS: 'enr' (operador + EN) y 'reportes' (procedimientos ATT&CK + TRAM-dev). Medido en TRAM-TEST, AnnoCTR (oracion y fragmento), operador y alertas. Sin correcciones.
Uso: MODELO=Qwen/Qwen3-Embedding-4B .venv/bin/python -I vector/exp_ensamble2.py"""
import json, sys
from pathlib import Path
import numpy as np
R = Path(__file__).parent.parent; sys.path.insert(0, str(R / "colab"))
exec(open(R / "vector/exp_annoctr_diag.py").read().split("INS = ")[0].replace("from modal_lora import app, embeber", ""))   # reutiliza: ents, ix, fam, nm, F (filas de AnnoCTR unicas)
from modal_lora import app, embeber
INS = "Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
D = np.load(R / "data/ft/q-4b-enr/E_enr.npy"); lab = np.array([ix[r["lab"]] for r in F])
# vectores guardados antes
mods = ("q-4b-enr", "q-4b-reportes"); Qt = {m: np.load(R / f"data/ft/{m}/Q_tram.npy") for m in mods}; Qe = {m: np.load(R / f"data/ft/{m}/Q_examen.npy") for m in mods}
Qa = {}
with app.run():
    for m in mods:
        for v in ("oracion", "mencion"):
            T = [r[v] for r in F]; Qa[(m, v)] = np.concatenate([np.array(embeber.remote(m, T[i:i + 1000], INS), dtype=np.float32) for i in range(0, len(T), 1000)])
t = open(R / "vector/exp_tram.py").read(); i = t.index('INS = "Instruct:')
ns = {"__file__": str(R / "vector/exp_tram.py")}; exec(t[:i].replace('vistos, filas, sin_id, fuga = set(), [], 0, 0', 'vistos, filas, sin_id, fuga = set(), [], 0, 0\nDOCS = []').replace('filas.append((x["text"], x["label"]))', 'filas.append((x["text"], x["label"])); DOCS.append(x["doc_title"])'), ns)
L_tram = np.array([ix[l] for l in ns["L"]]); dev_inf = set(json.load(open(R / "data/externo/tram_dev_informes.json"))); test = np.array([d not in dev_inf for d in ns["DOCS"]])
OP = json.load(open(R / "tests/espanol/consultas_operador.json")); AL = json.load(open(R / "tests/espanol/alertas_deepseek.json")); lo = np.array([ix[a["tecnica"]] for a in OP]); la = np.array([ix[a["tecnica"]] for a in AL])
def acep(l): return {ents[l], fam(ents[l])} | {e for e in ents if e.startswith(ents[l] + ".")}
def t(S, L, ph=False):
    o = np.argsort(-S, axis=1)[:, :10]; a = np.mean([o[k, 0] == L[k] for k in range(len(L))]) * 100
    b = np.mean([(any(ents[j] in acep(L[k]) for j in o[k]) if ph else L[k] in o[k]) for k in range(len(L))]) * 100; return f"{b:5.1f}/{a:4.1f}"
filas = [("TRAM-TEST", lambda m: Qt[m][test] @ D.T, L_tram[test]), ("AnnoCTR oracion", lambda m: Qa[(m, "oracion")] @ D.T, lab), ("AnnoCTR fragmento", lambda m: Qa[(m, "mencion")] @ D.T, lab), ("OPERADOR sint.", lambda m: Qe[m][:120] @ D.T, lo), ("ALERTAS sint.", lambda m: Qe[m][120:] @ D.T, la)]
print(f"{'examen (top-10 / top-1)':<20}| {'enr':<11}| {'reportes':<11}| {'promedio':<11}| {'prom. 0.3 enr + 0.7 rep':<24}| promedio, padre/hijo top-10")
for nom, f, L in filas:
    S1, S2 = f("q-4b-enr"), f("q-4b-reportes")
    print(f"{nom:<20}| {t(S1, L):<11}| {t(S2, L):<11}| {t((S1 + S2) / 2, L):<11}| {t(0.3 * S1 + 0.7 * S2, L):<24}| {t((S1 + S2) / 2, L, True):<6}", flush=True)
