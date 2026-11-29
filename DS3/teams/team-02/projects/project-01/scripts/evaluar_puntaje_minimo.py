"""Segunda capa del filtro de intención: puntaje MÍNIMO de la mejor técnica. Mide, con embeddings REALES (Modal) y Qdrant, el puntaje de la técnica #1 para
POSITIVOS (consultas y alertas reales en español) y NEGATIVOS que la primera capa deja pasar (frases engañosas con palabras como «cuenta» o «proceso»), y escoge los umbrales
con la mitad A (índices pares) para REPORTAR con la mitad B. Dos umbrales: para consultas 'dudosas' (solo palabras ambiguas) y para 'altas' (señal fuerte).
Uso: .venv/bin/python -I scripts/evaluar_puntaje_minimo.py"""
import json
import sys
import warnings
from pathlib import Path

import numpy as np

warnings.filterwarnings("ignore")
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R)); sys.path.insert(0, str(R / "scripts"))
from app import buscador, config as C, embedder, intencion as I  # noqa: E402
from evaluar_intencion import neg, pos  # noqa: E402

def top1(textos):
    out = []
    for i in range(0, len(textos), 32):
        for v in embedder.embeber(textos[i:i + 32]):
            out.append(buscador._qdrant().query_points(C.COLECCION, query=v, limit=1).points[0].score)
    return np.array(out)

def curva(p, n, umbrales):
    return [(u, float((p >= u).mean()), float((n >= u).mean())) for u in umbrales]

if __name__ == "__main__":
    dud_pos = [t for t in pos if I.clasificar(t) == ("observacion", "dudosa")]; alt_pos = [t for t in pos if I.clasificar(t) == ("observacion", "alta")]
    engan = [t for t in neg["enganosas"] if I.clasificar(t)[0] == "observacion"]
    print(f"positivos: {len(alt_pos)} altas, {len(dud_pos)} dudosas; negativos que pasan la 1.ª capa: {len(engan)} (de {len(neg['enganosas'])} engañosas)")
    s_alt, s_dud, s_eng = top1(alt_pos), top1(dud_pos), top1(engan)
    # control: charla y fuera de tema SI se hubieran buscado
    ctrl = top1(neg["charla"] + neg["fuera_de_tema"])
    q = lambda a: f"mediana {np.median(a):.3f}  p5 {np.percentile(a, 5):.3f}  p95 {np.percentile(a, 95):.3f}  mín {a.min():.3f}  máx {a.max():.3f}"
    print(f"\nPuntaje de la técnica #1 (cuanto más alto, mejor encaja):")
    print(f"  positivos 'alta'     : {q(s_alt)}")
    print(f"  positivos 'dudosa'   : {q(s_dud)}")
    print(f"  engañosas (negativo) : {q(s_eng)}")
    print(f"  control charla+fuera : {q(ctrl)}   (solo informativo: la 1.ª capa ya los frena)")
    # umbral por mitades: A decide, B reporta
    dA, dB = s_dud[0::2], s_dud[1::2]; eA, eB = s_eng[0::2], s_eng[1::2]
    cand = np.round(np.arange(0.30, 0.70, 0.01), 2)
    # objetivo: conservar >= 95 % de los positivos dudosos de A y rechazar lo más posible de las engañosas de A
    u = next((x for x in cand[::-1] if (dA >= x).mean() >= 0.95), cand[0])
    print(f"\nUmbral 'dudosa' elegido con A (retiene >=95 % de positivos): {u:.2f}")
    for nombre, p_, n_ in (("A (ajuste)", dA, eA), ("B (reporte)", dB, eB)):
        print(f"  {nombre}: positivos dudosos que pasan {(p_ >= u).mean():.0%}; engañosas que pasan {(n_ >= u).mean():.0%} (rechaza {(n_ < u).mean():.0%})")
    print("\nCurva completa (umbral: positivos dudosos retenidos / engañosas que pasan) con TODO:")
    for x, a, b in curva(s_dud, s_eng, [0.35, 0.40, 0.42, 0.44, 0.46, 0.48, 0.50, 0.52, 0.55]): print(f"  {x:.2f}: {a:.0%} / {b:.0%}")
    ua = float(np.percentile(s_alt, 1)); print(f"\nUmbral 'alta' (percentil 1 de los positivos 'alta'): {ua:.3f} -> solo avisa 'ninguna encaja con confianza' si la mejor queda por debajo")
    json.dump({"umbral_dudosa": float(u), "umbral_alta": ua}, open(R / "data/umbrales_intencion.json", "w"))
