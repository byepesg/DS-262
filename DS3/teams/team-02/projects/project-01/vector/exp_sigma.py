#!/usr/bin/env python3
"""E13: conocimiento de herramientas desde reglas Sigma de ENTRENAMIENTO, solo en el canal disperso. Solo A y B (C no se evalua).
Exclusiones (anti-fuga): toda regla cuyo archivo o id esta en B o C, y toda regla con titulo parecido (Jaccard >= 0.5 de palabras) a un caso de B o C.
Todo en CPU. Uso: CUDA_VISIBLE_DEVICES= .venv/bin/python -I vector/exp_sigma.py"""
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

import torch

torch.set_num_threads(4)
sys.path.insert(0, str(Path(__file__).parent))
import exp_sparse as xs  # noqa: E402
import yaml  # noqa: E402
from fusion import rrf  # noqa: E402
from lab_local import BASE, TUNED, cargar_modelo, emb_docs, lista_densa, puesto, tec  # noqa: E402
from lab_local2 import puesto_fam, resumen  # noqa: E402

RAIZ = Path(__file__).parent.parent
CASOS = {s: json.loads((RAIZ / "tests" / f).read_text()) for s, f in
         (("A", "casos_busqueda.json"), ("B", "casos_sigma_B.json"), ("C", "casos_sigma_C_congelado.json"))}
palabras = lambda t: set(re.findall(r"[a-z0-9]+", t.lower()))  # noqa: E731

# ---- reglas Sigma de entrenamiento
excl_arch = {c["archivo"] for s in "BC" for c in CASOS[s]}
excl_id = {c["sigma_id"] for s in "BC" for c in CASOS[s]}
excl_tit = [palabras(c["consulta"]) for s in "BC" for c in CASOS[s]]
ids_validos = {c["entity_id"] for c in tec}
por_tec = defaultdict(list)
n_total = n_excl = 0
for f in sorted((RAIZ / "data/raw/sigma-src/rules").rglob("*.yml")):
    try:
        r = yaml.safe_load(f.read_text())
    except Exception:
        continue
    if not isinstance(r, dict) or "title" not in r:
        continue
    n_total += 1
    rel = str(f.relative_to(RAIZ / "data/raw/sigma-src"))
    tw = palabras(r["title"])
    if rel in excl_arch or r.get("id") in excl_id or any(len(tw & e) / max(1, len(tw | e)) >= 0.5 for e in excl_tit):
        n_excl += 1
        continue
    for tg in r.get("tags") or []:
        m = re.fullmatch(r"attack\.(t\d{4}(?:\.\d{3})?)", str(tg).lower())
        if m and m.group(1).upper() in ids_validos:
            por_tec[m.group(1).upper()].append((r["title"], " ".join(str(r.get("description", "")).split())))
print(f"reglas Sigma: {n_total} | excluidas por anti-fuga: {n_excl} | tecnicas con texto Sigma: {len(por_tec)}")


def construir(proc=400, det=150, sig_modo=None, sig_max=0):
    """Igual que exp_sparse.construir (V6) mas texto Sigma opcional ('titulos' o 'titulos+desc')."""
    docs = defaultdict(str)
    for c in xs.chunks:
        if c["tipo"] == "Technique":
            docs[c["entity_id"]] += " " + c["texto"]
    for e in docs:
        docs[e] += " " + xs.recortar(xs.proc.get(e, []), proc) + " " + xs.recortar(xs.det.get(e, []), det)
        if sig_modo:
            t = [a if sig_modo == "titulos" else f"{a}. {b}" for a, b in por_tec.get(e, [])]
            docs[e] += " " + xs.recortar(t, sig_max)
    tf = {e: Counter(xs.tok(t, False)) for e, t in docs.items()}
    N = len(tf)
    df = Counter(t for c in tf.values() for t in c)
    inv = defaultdict(list)
    for e, c in tf.items():
        for t, f in c.items():
            inv[t].append((e, float(f)))
    idf = {t: math.log(1 + (N - n + 0.5) / (n + 0.5)) for t, n in df.items()}

    def buscar(q, k=40):
        pts = defaultdict(float)
        for t, qf in Counter(xs.tok(q, False)).items():
            for e, w in inv.get(t, ()):
                pts[e] += qf * idf[t] * w
        return [e for e, _ in sorted(pts.items(), key=lambda x: (-x[1], x[0]))[:k]]
    return buscar


modelo = cargar_modelo(TUNED)
D = emb_docs(None, BASE, "passage: ")
Qd = {s: modelo.encode(["query: " + c["consulta"] for c in CASOS[s]], normalize_embeddings=True, show_progress_bar=False) for s in "AB"}
VAR = {"V6 base (proc400+det150)": {},
       "+ Sigma titulos (150 palabras)": dict(sig_modo="titulos", sig_max=150),
       "+ Sigma titulos (400)": dict(sig_modo="titulos", sig_max=400),
       "+ Sigma titulos+descripcion (150)": dict(sig_modo="titulos+desc", sig_max=150),
       "+ Sigma titulos+descripcion (400)": dict(sig_modo="titulos+desc", sig_max=400)}
print(f"\n{'variante':<36}| solo disperso B       | fusion A              | fusion B exacto       | fusion B familia\n(top1/n top3 top10 MRR)")
for nombre, kw in VAR.items():
    sp = construir(**kw)
    fila = f"{nombre:<36}| {resumen([puesto(sp(c['consulta'], 40), c['esperado']) for c in CASOS['B']]):<22}"
    fus = {s: [(rrf([lista_densa(Qd[s][i], D, 40), sp(c["consulta"], 40)], k=20, top=40), c["esperado"]) for i, c in enumerate(CASOS[s])] for s in "AB"}
    fila += f"| {resumen([puesto(l, e) for l, e in fus['A']]):<22}| {resumen([puesto(l, e) for l, e in fus['B']]):<22}| {resumen([puesto_fam(l, e) for l, e in fus['B']])}"
    print(fila, flush=True)
