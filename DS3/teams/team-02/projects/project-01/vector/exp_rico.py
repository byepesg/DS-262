#!/usr/bin/env python3
"""E19: consulta mas rica (titulo + descripcion + cadenas de la deteccion) en B. Sin tags ni referencias. Solo B (C no se toca). CPU."""
import json, re, sys
from pathlib import Path
import yaml
sys.path.insert(0, str(Path(__file__).parent))
from exp_sparse import construir
from fusion import rrf
from lab_local import BASE, TUNED, cargar_modelo, emb_docs, lista_densa
from local_eval import CONJ
R = Path(__file__).parent.parent
AUD = json.loads((R / "tests/auditoria_B.json").read_text()); B = CONJ["B"]
def cadenas(det, maxp=60):
    out = []
    def rec(x):
        if isinstance(x, dict):
            for k, v in x.items():
                if k not in ("condition", "timeframe"): rec(v)
        elif isinstance(x, list): [rec(v) for v in x]
        elif isinstance(x, str): out.append(re.sub(r"[\\/|*?'\"]+", " ", x))
    rec(det); return " ".join(" ".join(out).split()[:maxp])
def texto(c, modo):
    r = yaml.safe_load((R / "data/raw/sigma-src" / c["archivo"]).read_text())
    d = " ".join(str(r.get("description", "")).split())
    if modo == "titulo": return c["consulta"]
    if modo == "t+desc": return f"{c['consulta']}. {d}"
    return f"{c['consulta']}. {d}. {cadenas(r.get('detection'))}"
m = cargar_modelo(TUNED); D = emb_docs(None, BASE, "passage: "); sp = construir(expandir_proc=400, expandir_det=150)
def pos(l, buenas):
    p = [i + 1 for i, e in enumerate(l[:10]) if e in buenas]; return min(p) if p else None
def res(ps):
    n = len(ps); return f"{sum(p == 1 for p in ps):>2}/{n} {sum(bool(p) and p <= 3 for p in ps):>2} {sum(bool(p) for p in ps):>2} MRR {sum(1 / p for p in ps if p) / n:.3f}"
if __name__ == "__main__":
    print(f"{'denso | disperso':<26}| {'CRUDA':<22}| AUDITADA")
    for dm, sm in [("titulo", "titulo"), ("titulo", "t+desc"), ("titulo", "t+desc+det"), ("t+desc", "t+desc"), ("t+desc", "t+desc+det"), ("t+desc+det", "t+desc+det")]:
        Qd = m.encode(["query: " + texto(c, dm) for c in B], normalize_embeddings=True, show_progress_bar=False)
        L = [rrf([lista_densa(Qd[i], D, 40), sp(texto(c, sm), 40)], k=20, top=40) for i, c in enumerate(B)]
        cru = [pos(l, set(c["esperado"])) for l, c in zip(L, B)]; aud = [pos(l, set(AUD[c["sigma_id"]]["aceptadas"])) for l, c in zip(L, B)]
        print(f"{dm + ' | ' + sm:<26}| {res(cru):<22}| {res(aud)}", flush=True)
