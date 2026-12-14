"""Fusion de rankings (RRF) con heap. Pensado para migrar tal cual a aegis.ds.

RRF (Cormack et al. 2009): puntaje(d) = sum_i peso_i / (k + posicion_i(d)). No necesita que los puntajes de
las listas sean comparables (el denso y el disperso usan escalas distintas), solo las posiciones.
"""
import heapq


def rrf(listas: list[list[str]], pesos: list[float] | None = None, k: int = 60, top: int = 10) -> list[str]:
    pesos = pesos or [1.0] * len(listas)
    pts: dict[str, float] = {}
    for lista, w in zip(listas, pesos):
        for pos, eid in enumerate(lista, 1):
            pts[eid] = pts.get(eid, 0.0) + w / (k + pos)
    # nlargest = heap de tamano `top`: O(n log top), no ordena todo. Desempate por id para ser determinista.
    return [e for _, e in heapq.nlargest(top, ((v, e) for e, v in sorted(pts.items(), reverse=True)))]
