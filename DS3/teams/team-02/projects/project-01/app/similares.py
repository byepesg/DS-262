"""Incidentes parecidos: vectoriza un incidente por sus RASGOS ESTRUCTURADOS (no por texto) y busca los casos ya cerrados mas cercanos con el coseno de aegis.ds
(Vector + top_k_cosine, heap propio). Solo SUGIERE: muestra como acabaron casos parecidos, nunca decide ni responde al incidente.
Rasgos: tecnicas (y su tecnica padre, a media fuerza), tacticas, transiciones ORDENADAS entre tacticas, tipo de acciones y nivel. Cada rasgo pesa por rareza (IDF sobre los casos cerrados):
una tecnica que aparece en todos los casos no distingue a ninguno. Si nada se parece lo bastante, se ABSTIENE en vez de mostrar el menos malo."""
from __future__ import annotations

import math

from aegis.ds import Vector, top_k_cosine

RESULTADOS = ("falso_positivo", "confirmado", "mitigado")
UMBRAL = 0.55            # por debajo de este coseno no se muestra nada (abstencion); se ajusta con scripts/evaluar_similares.py
PESO = {"t": 1.0, "p": 0.5, "ta": 0.8, "tr": 0.7, "ac": 0.5, "nv": 0.4}   # peso base por familia de rasgo


def rasgos(inc: dict) -> list[str]:
    """Rasgos de un incidente tal como lo devuelve incidentes.construir (sin duplicados)."""
    r: set[str] = set()
    for h in inc.get("hallazgos", []):
        t = h.get("tecnica")
        if t:
            r.add(f"t:{t}")
            if "." in t: r.add(f"p:{t.split('.')[0]}")
        if h.get("accion"): r.add(f"ac:{h['accion']}")
    orden = inc.get("tacticas_en_orden") or []
    r.update(f"ta:{t}" for t in orden)
    r.update(f"tr:{a}>{b}" for a, b in zip(orden, orden[1:]))
    if inc.get("nivel"): r.add(f"nv:{inc['nivel']}")
    return sorted(r)


def _idf(casos: list[list[str]]) -> dict[str, float]:
    df: dict[str, int] = {}
    for c in casos:
        for f in set(c): df[f] = df.get(f, 0) + 1
    n = len(casos)
    return {f: math.log((n + 1) / (d + 0.5)) + 1.0 for f, d in df.items()}


def _vec(r: list[str], vocab: dict[str, int], idf: dict[str, float]) -> Vector:
    v = [0.0] * len(vocab)
    for f in r:
        v[vocab[f]] = PESO.get(f.split(":", 1)[0], 0.5) * idf.get(f, math.log(2.0) + 1.0)       # rasgo nunca visto en los casos: peso de un rasgo unico
    return Vector(v)


def parecidos(inc: dict, casos: list[dict], k: int = 3, umbral: float = UMBRAL) -> dict:
    """casos: documentos con `rasgos` y `resultado`. Devuelve los k mas parecidos que pasan el umbral, o la abstencion."""
    base = [c for c in casos if c.get("rasgos")]
    if not base: return {"casos": [], "abstiene": True, "motivo": "Todavía no hay incidentes cerrados con los que comparar."}
    q = rasgos(inc)
    if not q: return {"casos": [], "abstiene": True, "motivo": "Este incidente no tiene técnicas ni etapas con las que comparar."}
    idf = _idf([c["rasgos"] for c in base])
    vocab: dict[str, int] = {}
    for r in [q] + [c["rasgos"] for c in base]:
        for f in r: vocab.setdefault(f, len(vocab))
    filas = [_vec(c["rasgos"], vocab, idf) for c in base]
    out = []
    for i, s in top_k_cosine(_vec(q, vocab, idf), filas, k):
        if s < umbral: break
        c = base[i]
        out.append({"id": c.get("incidente_id"), "similitud": round(s, 3), "resultado": c["resultado"], "conteo": {c["resultado"]: 1}, "veces": 1, "nota": c.get("nota", ""), "titulo": c.get("titulo", ""), "cerrado": c.get("cerrado"),
                    "en_comun": sorted(set(q) & set(c["rasgos"]), key=lambda f: -idf.get(f, 0))[:6]})
    if not out: return {"casos": [], "abstiene": True, "motivo": f"Ningún incidente cerrado se parece lo bastante (el más cercano llega a {max(s for _, s in top_k_cosine(_vec(q, vocab, idf), filas, 1)):.2f}, el mínimo es {umbral:.2f})."}
    return {"casos": out, "abstiene": False, "motivo": ""}


def reordenar(q: list[str], cands: list[dict], df: dict[str, int], n: int, k: int = 3, umbral: float = UMBRAL) -> dict:
    """Segunda etapa de la busqueda en Qdrant: coseno EXACTO (aegis.ds) con IDF global (df de cada rasgo y n estructuras). cands: [{rasgos, p: payload}]."""
    idf = {f: math.log((n + 1) / (d + 0.5)) + 1.0 for f, d in df.items() if d > 0}
    vocab: dict[str, int] = {}
    for r in [q] + [c["rasgos"] for c in cands]:
        for f in r: vocab.setdefault(f, len(vocab))
    filas = [_vec(c["rasgos"], vocab, idf) for c in cands]; mejores = top_k_cosine(_vec(q, vocab, idf), filas, k)
    out = []
    for i, s in mejores:
        if s < umbral: break
        p = cands[i]["p"]; res = max(p["conteo"], key=p["conteo"].get)
        out.append({"id": (p.get("ejemplos") or [None])[0], "similitud": round(s, 3), "resultado": res, "conteo": p["conteo"], "veces": p["n"], "nota": "", "titulo": p.get("titulo", ""), "cerrado": p.get("ultimo"),
                    "fuente": p.get("fuente", "organizacion"), "firma": p.get("firma"), "ejemplos": p.get("ejemplos", []), "en_comun": sorted(set(q) & set(cands[i]["rasgos"]), key=lambda f: -idf.get(f, 0))[:6]})
    if not out: return {"casos": [], "abstiene": True, "motivo": f"Ningún caso se parece lo bastante (el más cercano llega a {mejores[0][1]:.2f}, el mínimo es {umbral:.2f})."}
    return {"casos": out, "abstiene": False, "motivo": ""}
