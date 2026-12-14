#!/usr/bin/env python3
"""Distribucion del puesto de la tecnica correcta (4B LoRA, docs enriquecidos), techo de un evaluador sobre el top-10 y precision-vs-cobertura usando solo el margen del buscador. Sin Gemini, sin C."""
import json, sys
from pathlib import Path
import numpy as np
R = Path(__file__).parent.parent
OP = json.loads((R / "tests/espanol/consultas_operador.json").read_text()); AL = json.loads((R / "tests/espanol/alertas_deepseek.json").read_text())
ents = json.load(open(R / "colab/bundle_q/ents.json")); D = np.load(R / "data/ft/q-4b-enr/E_enr.npy"); Q = np.load(R / "data/ft/q-4b-enr/Q_examen.npy")
conj = {"OPERADOR": (Q[:120], [a["tecnica"] for a in OP]), "ALERTAS": (Q[120:], [a["tecnica"] for a in AL])}
for nom, (q, lab) in conj.items():
    S = q @ D.T; o = np.argsort(-S, axis=1); pos = []
    for oo, l in zip(o, lab):
        r = [ents[i] for i in oo].index(l) + 1; pos.append(r)
    pos = np.array(pos); n = len(pos)
    print(f"\n=== {nom} (n={n}), 4B LoRA sin correccion")
    print("  puesto de la correcta:  1: %d | 2: %d | 3: %d | 4-5: %d | 6-10: %d | 11-30: %d | >30: %d" % ((pos == 1).sum(), (pos == 2).sum(), (pos == 3).sum(), ((pos >= 4) & (pos <= 5)).sum(), ((pos >= 6) & (pos <= 10)).sum(), ((pos > 10) & (pos <= 30)).sum(), (pos > 30).sum()))
    print("  acumulado  top1 %.1f%% | top3 %.1f%% | top5 %.1f%% | top10 %.1f%% | top20 %.1f%%" % tuple(100 * (pos <= k).mean() for k in (1, 3, 5, 10, 20)))
    print("  TECHO de un evaluador perfecto sobre el top-10: top-1 pasaria de %.1f%% a %.1f%% (ganancia posible: %.1f puntos)" % (100 * (pos == 1).mean(), 100 * (pos <= 10).mean(), 100 * ((pos <= 10).mean() - (pos == 1).mean())))
    # confianza del buscador: margen entre el 1.o y el 2.o puntaje -> precision de top-1 a distinta cobertura
    top = np.sort(S, axis=1)[:, ::-1]; marg = top[:, 0] - top[:, 1]; acierto = pos == 1; orden = np.argsort(-marg)
    print("  precision del top-1 si SOLO se responde cuando el margen es alto (cobertura -> precision):")
    for cob in (1.0, 0.75, 0.5, 0.35, 0.25):
        k = max(1, int(round(cob * n))); sel = orden[:k]; print(f"    cobertura {cob*100:5.1f}% ({k:>3} consultas) -> top-1 correcto {acierto[sel].mean()*100:5.1f}%  | correcta dentro del top-3: {(pos[sel] <= 3).mean()*100:5.1f}%")
