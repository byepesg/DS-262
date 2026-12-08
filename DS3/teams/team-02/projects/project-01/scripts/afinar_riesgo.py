"""Afina el factor de ETAPAS del riesgo con protocolo limpio: se elige con la semilla 1 y se reporta la 2025. Compara contra la línea base 'severidad máxima sola', que es la que hay que ganar.
Variantes: V0 actual (+8 por etapa extra); V1 V0 + bono si la cadena llega a Exfiltración/Impacto con 3+ etapas; V2 etapas ponderadas por gravedad de la etapa; V3 V2 + bono final;
V4 como V1 pero SIN las +8 por etapa (solo cuenta si hay etapa final grave). Datos sintéticos (mis supuestos): prueban sensibilidad, no el mundo real.
Uso: .venv/bin/python -I scripts/afinar_riesgo.py"""
import collections
import sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R)); sys.path.insert(0, str(R / "scripts"))
import numpy as np  # noqa: E402

from app import almacen, incidentes, wazuh  # noqa: E402
from generar_demo import generar  # noqa: E402

COMPARTIDAS = {"198.51.100.20", "10.20.0.15", "10.99.0.7"}
GRAVEDAD = {"TA0043": 1, "TA0042": 1, "TA0001": 6, "TA0002": 5, "TA0003": 7, "TA0004": 8, "TA0005": 5, "TA0112": 8, "TA0006": 8, "TA0007": 3, "TA0008": 10, "TA0009": 8, "TA0011": 8, "TA0010": 14, "TA0040": 14}
FINAL = {"TA0010", "TA0040"}


def etapas_v(nombre, i):
    t = set(i["tacticas"]); n = len(t); fin = bool(t & FINAL) and n >= 3
    if nombre == "V0 actual (+8 por etapa extra)": return 8.0 * max(0, n - 1)
    if nombre == "V1 V0 + bono etapa final (+12)": return 8.0 * max(0, n - 1) + (12 if fin else 0)
    if nombre == "V2 etapas ponderadas por gravedad": g = sorted((GRAVEDAD.get(x, 6) for x in t), reverse=True); return 0.9 * sum(g[:-1]) if len(g) > 1 else 0.0
    if nombre == "V3 V2 + bono etapa final (+10)": g = sorted((GRAVEDAD.get(x, 6) for x in t), reverse=True); return (0.9 * sum(g[:-1]) if len(g) > 1 else 0.0) + (10 if fin else 0)
    if nombre == "V4 solo bono etapa final (+25), sin +8": return 25 if fin else 0.0
    raise KeyError(nombre)


NOMBRES = ["V0 actual (+8 por etapa extra)", "V1 V0 + bono etapa final (+12)", "V2 etapas ponderadas por gravedad", "V3 V2 + bono etapa final (+10)", "V4 solo bono etapa final (+25), sin +8"]


def datos(sem):
    ev, verdad = generar(sem); docs = []
    ing = wazuh.Ingestor(lambda h: docs.append(almacen.doc_alerta(h)) or True, buscar_semantico=None, nivel_min=0)
    for a in ev: ing.recibir(a, "demo-sintetico")
    ing.procesar(10000)
    out = []
    for i in incidentes.construir(docs, ips_compartidas=COMPARTIDAS):
        t = collections.Counter(verdad[h["id"]]["tipo"] for h in i["hallazgos"]); n = i["n_hallazgos"]
        etq = "ataque" if t["ataque"] / n >= .5 else ("autorizado" if t["autorizado"] / n >= .5 else "no-ataque")
        if etq != "autorizado": out.append((i, etq))
    return out


def auc(pos, neg): pos, neg = np.array(pos), np.array(neg); return float((pos[:, None] > neg[None, :]).mean() + .5 * (pos[:, None] == neg[None, :]).mean())


def medir(filas, fn):
    pos = [fn(i) for i, e in filas if e == "ataque"]; neg = [fn(i) for i, e in filas if e == "no-ataque"]; k = len(pos)
    orden = sorted(filas, key=lambda f: fn(f[0]), reverse=True)
    return auc(pos, neg), sum(e == "ataque" for _, e in orden[:k]) / k


def riesgo(i, nombre):
    d = i["desglose"]; return min(100.0, d["severidad_maxima"] + etapas_v(nombre, i) + d["repeticion"] + d["secuencia"])


if __name__ == "__main__":
    A, B = datos(1), datos(2025)
    print(f"{'variante':44s} | semilla 1 (ajuste): AUC  prec@k | semilla 2025 (reporte): AUC  prec@k")
    b = (lambda i: i["desglose"]["severidad_maxima"])
    print(f"{'LÍNEA BASE: severidad máxima sola':44s} |                    {medir(A, b)[0]:.3f}  {medir(A, b)[1]:5.0%} |                         {medir(B, b)[0]:.3f}  {medir(B, b)[1]:5.0%}")
    res = {}
    for n in NOMBRES:
        a, bb = medir(A, lambda i: riesgo(i, n)), medir(B, lambda i: riesgo(i, n)); res[n] = (a, bb)
        print(f"{n:44s} |                    {a[0]:.3f}  {a[1]:5.0%} |                         {bb[0]:.3f}  {bb[1]:5.0%}")
    mejor = max(NOMBRES, key=lambda n: res[n][0][0] + res[n][0][1]); print(f"\nmejor según la semilla 1: {mejor} -> en 2025: AUC {res[mejor][1][0]:.3f}, precisión@k {res[mejor][1][1]:.0%}")
