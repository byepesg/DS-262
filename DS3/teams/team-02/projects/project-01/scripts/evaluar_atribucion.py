"""Calibra cuándo AEGIS puede NOMBRAR a un grupo de ATT&CK. Datos REALES: perfiles de técnicas de los grupos de MITRE ATT&CK 20.1.
Se simula una cadena de k técnicas de un grupo (con una fracción de ruido: técnicas que no son suyas, como actividad legítima o de otro actor) y se mide: de las veces que AEGIS nombra a un grupo,
¿cuántas es el correcto? (precisión) y ¿en cuántas cadenas se atreve a nombrar? (cobertura). Se ajusta con las semillas 0-9 y se reporta con las 100-109.
Límite: las cadenas simuladas son subconjuntos del perfil público (optimistas); un SOC real verá mezclas. Uso: .venv/bin/python -I scripts/evaluar_atribucion.py"""
import random
import sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R))
import itertools  # noqa: E402

from app import relevancia as V  # noqa: E402


def simular(semillas, k, ruido, etapas=4):
    perf = {g: sorted(P) for g, P in V._datos()["perfiles"].items() if len(P) >= 10}; todas = sorted({t for P in perf.values() for t in P}); filas = []
    for s in semillas:
        rnd = random.Random(s)
        for g, P in perf.items():
            ts = set(rnd.sample(P, min(k, len(P))))
            for _ in range(int(round(k * ruido))): ts.discard(rnd.choice(sorted(ts))); ts.add(rnd.choice(todas))
            filas.append((g, ts))
    return filas


def medir(filas, **kw):
    n = ok = 0
    for g, ts in filas:
        a = V.atribucion(ts, 4, **kw)
        if a: n += 1; ok += a["id"] == g
    return n, ok, len(filas)


if __name__ == "__main__":
    A, B = list(range(0, 10)), list(range(100, 110))
    print(f"{len(V._datos()['perfiles'])} grupos con perfil. Umbrales actuales: cobertura>={V.COBERTURA_MIN}, margen>={V.MARGEN_MIN}, coincidencias>={V.COINCIDENCIAS_MIN}, >= {V.MIN_TECNICAS} técnicas y >= {V.MIN_ETAPAS} etapas.\n")
    print("Sin umbrales (siempre nombrar al primero) vs con ellos, por tamaño de cadena (k) y ruido; semillas de REPORTE:")
    print(f"{'k':>3} {'ruido':>5} | siempre nombrar: precisión | con umbrales: se atreve en  precisión")
    for k in (5, 8, 12):
        for ruido in (0.0, 0.2, 0.4):
            f = simular(B, k, ruido)
            n0 = ok0 = 0
            for g, ts in f:
                pg = V.puntajes_grupos(ts)
                if pg: n0 += 1; ok0 += pg[0][0] == g
            n, ok, tot = medir(f)
            print(f"{k:>3} {ruido:>5.0%} |          {ok0 / max(1, n0):>6.1%}        |        {n / tot:>6.1%}      {ok / max(1, n):>6.1%}")
    print("\nBúsqueda de umbrales con las semillas de AJUSTE (k=12, ruido 20 %), objetivo: precisión >= 95 % maximizando cobertura:")
    f = simular(A, 12, 0.2); mejores = []
    for c, m, co in itertools.product((0.5, 0.6, 0.7, 0.8, 0.9), (0.05, 0.15, 0.25, 0.35, 0.5), (3, 4, 5, 6, 8)):
        n, ok, tot = medir(f, cobertura=c, margen=m, coincidencias=co)
        if n: mejores.append((ok / n, n / tot, c, m, co))
    cand = sorted([x for x in mejores if x[0] >= 0.95], key=lambda x: -x[1])[:5]
    for p, cov, c, m, co in cand: print(f"  cobertura>={c} margen>={m} coincidencias>={co}: precisión {p:.1%}, se atreve en {cov:.1%}")
    if cand:
        _, _, c, m, co = cand[0]; print(f"\nLa mejor según A -> se REPORTA con B (semillas {B[0]}-{B[-1]}):")
        for k in (8, 12, 16):
            for ruido in (0.0, 0.2, 0.4):
                n, ok, tot = medir(simular(B, k, ruido), cobertura=c, margen=m, coincidencias=co); print(f"  k={k:2d} ruido {ruido:.0%}: se atreve en {n / tot:5.1%}, precisión {ok / max(1, n):6.1%}")
