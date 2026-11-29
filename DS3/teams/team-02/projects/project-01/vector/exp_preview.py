#!/usr/bin/env python3
"""VISTA PREVIA (sintetica, escrita por un agente Claude; NO es un examen humano): 60 consultas de operador en espanol, 1 por tecnica, 60 tecnicas al azar (semilla 21). Sin correcciones.
Uso: MODELO=Qwen/Qwen3-Embedding-4B .venv/bin/python -I vector/exp_preview.py q-4b-enr q-4b-fuerte q-4b-reportes"""
import json, sys
from pathlib import Path
import numpy as np
R = Path(__file__).parent.parent; sys.path.insert(0, str(R / "colab"))
from modal_lora import app, embeber
A = json.load(open(R / "tests/espanol/preview_agente/consultas_agente.json")); ents = json.load(open(R / "colab/bundle_q/ents.json")); ix = {e: i for i, e in enumerate(ents)}
INS = "Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
T = [a["consulta"] for a in A]; lab = np.array([ix[a["tecnica"]] for a in A]); fam = lambda e: e.split(".")[0]  # noqa: E731
def wilson(k, n, z=1.96):
    p = k / n; c = (p + z * z / (2 * n)) / (1 + z * z / n); m = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n); return f"{p*100:5.1f}% [{(c-m)*100:4.1f}-{(c+m)*100:4.1f}]"
print(f"{'modelo':<16}| {'top-10 (Wilson 95 %)':<24}| {'top-1':<24}| padre/hijo top-10")
for nombre in sys.argv[1:]:
    E = np.load(R / f"data/ft/{nombre}/E_enr.npy")
    with app.run(): Q = np.array(embeber.remote(nombre, T, INS), dtype=np.float32)
    o = np.argsort(-(Q @ E.T), axis=1)[:, :10]
    t10 = int(sum(l in r for l, r in zip(lab, o))); t1 = int(sum(r[0] == l for l, r in zip(lab, o)))
    ph = int(sum(any(ents[j] == ents[l] or ents[j].startswith(ents[l] + ".") or ents[l].startswith(ents[j] + ".") for j in r) for l, r in zip(lab, o)))
    print(f"{nombre:<16}| {wilson(t10, 60):<24}| {wilson(t1, 60):<24}| {ph/60*100:5.1f}%", flush=True)
