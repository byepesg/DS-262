#!/usr/bin/env python3
"""Compara estrategias de recuperacion sobre los conjuntos A (10 manuales), B (40 Sigma, para ajustar) y,
solo con --final, C (40 Sigma congelados). Uso: python3 -I vector/experimentos.py [--final]"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from fusion import rrf
from lab import RAIZ, metricas, preparar, puesto

CONJUNTOS = {"A": "casos_busqueda.json", "B": "casos_sigma_B.json", "C": "casos_sigma_C_congelado.json"}

ESTRATEGIAS = {
    "denso (solo)":            lambda L: L["d0"][:10],
    "disperso (solo)":         lambda L: L["s0"][:10],
    "hibrido directa (base)":  lambda L: rrf([L["d0"], L["s0"]]),
    "hibrido reescrita":       lambda L: rrf([L["d1"], L["s1"]]),
    "directa+reescrita (4)":   lambda L: rrf([L["d0"], L["s0"], L["d1"], L["s1"]]),
    # la consulta original pesa el doble: idea de DMQR-RAG (la reescritura a veces empeora; no sustituirla)
    "4 listas, original x2":   lambda L: rrf([L["d0"], L["s0"], L["d1"], L["s1"]], pesos=[2, 2, 1, 1]),
    "4 listas, k=20":          lambda L: rrf([L["d0"], L["s0"], L["d1"], L["s1"]], k=20),
    "4 listas, denso x2":      lambda L: rrf([L["d0"], L["s0"], L["d1"], L["s1"]], pesos=[2, 1, 2, 1]),
}


def evaluar(estrategias: dict, sets: list[str]) -> dict:
    out = {}
    for s in sets:
        casos = json.loads((RAIZ / "tests" / CONJUNTOS[s]).read_text())
        L = preparar([c["consulta"] for c in casos])
        for nombre, f in estrategias.items():
            out.setdefault(nombre, {})[s] = metricas([puesto(f(L[c["consulta"]]), c["esperado"]) for c in casos])
    return out


def imprimir(res: dict, sets: list[str]) -> None:
    print(f"{'estrategia':<26}" + "".join(f"| {s}: top1 top3 top10  MRR " for s in sets))
    for nombre, por_set in res.items():
        fila = f"{nombre:<26}"
        for s in sets:
            m = por_set[s]
            fila += f"|    {m['top1']:>3}/{m['n']:<2}{m['top3']:>4}{m['top10']:>5}  {m['mrr']:.3f} "
        print(fila)


if __name__ == "__main__":
    sets = ["A", "B"] + (["C"] if "--final" in sys.argv else [])
    imprimir(evaluar(ESTRATEGIAS, sets), sets)
