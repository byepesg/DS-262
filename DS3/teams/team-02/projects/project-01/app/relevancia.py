"""Qué datos del contexto SIRVEN para lo que el analista pregunta y cuáles son humo. Reglas fijas, sin LLM, medibles.
- ATACANTES (grupos de ATT&CK): solo se mencionan si hay cadena (>= 3 etapas y >= 12 técnicas distintas) y la atribución es clara (cobertura alta y margen sobre el segundo grupo);
  o si el analista pregunta explícitamente por grupos. Muchos grupos comparten técnicas genéricas: sin certeza, no se nombran.
- MITIGACIONES: las genéricas (cubren >= 50 técnicas, p. ej. «User Account Management» en 123) casi nunca ayudan con un caso concreto: se omiten salvo que se pregunte por mitigaciones.
- CANDIDATAS: solo las que no quedan lejos de la mejor; el puntaje bajo se dice.
Umbrales calibrados con perfiles reales de MITRE: scripts/evaluar_atribucion.py."""
from __future__ import annotations

import math
import re

MIN_TECNICAS, MIN_ETAPAS = 12, 3                                  # medido: con 8 tecnicas y algo de ruido acierta ~59 %; con 12+ ~94 % (scripts/evaluar_atribucion.py)
COBERTURA_MIN, MARGEN_MIN, COINCIDENCIAS_MIN = 0.60, 0.15, 3      # ver scripts/evaluar_atribucion.py
GENERICA_DESDE = 50                                               # una mitigacion que cubre >= 50 tecnicas es generica

PIDE = {
    "descripcion": re.compile(r"\b(?:que es|qué es|describ\w*|explic\w*|significa|en que consiste|de que trata|cuentame (?:de|sobre)|definicion|definir)\b"),
    "grupos": re.compile(r"\b(?:quien(?:es)?|grupo|grupos|actor|actores|apt|atribu\w*|adversari\w*|atacante\w*|campan\w*|usa(?:n|do)?|utiliza(?:n)?)\b"),
    "mitigaciones": re.compile(r"\b(?:mitig\w*|prevenir|prevencion|evitar|defender|defensa|contrarrest\w*|bloquear|proteger|endurec\w*|hardening|remedi\w*|que hago|como (?:lo )?(?:paro|detengo|frenar)|contener|contencion)\b"),
    "deteccion": re.compile(r"\b(?:detect\w*|ver|buscar|logs?|evidencia|confirm\w*|verific\w*|revisar|monitore\w*|regla|sigma|query|consulta de busqueda)\b"),
}

def _norm(t: str) -> str:
    import unicodedata
    t = unicodedata.normalize("NFKD", t.lower()); return "".join(c for c in t if not unicodedata.combining(c))

def pregunta(texto: str) -> set[str]:
    """Qué pidió el analista (por palabras): grupos, mitigaciones, deteccion. Vacío = describió algo que vio (se le dan técnicas y qué verificar)."""
    n = _norm(texto); return {k for k, rx in PIDE.items() if rx.search(n)}

_cache: dict = {}
def _datos():
    if _cache: return _cache
    from . import grafo_local as L
    g = L._grafo(); meta = L._meta; perfiles: dict[str, set[str]] = {}; deg_m: dict[str, int] = {}; df: dict[str, int] = {}
    for k, v in meta.items():
        if not g.has_node(k): continue
        if v["tipo"] == "grupo":
            perfiles[k] = {padre(e.to) for e in g.neighbors(k) if e.label == "USES"}
            for t in perfiles[k]: df[t] = df.get(t, 0) + 1
        elif v["tipo"] == "mitigacion": deg_m[k] = sum(1 for e in g.neighbors(k) if e.label == "MITIGATED_BY")
    _cache.update(perfiles=perfiles, deg_m=deg_m, df=df, n=len(perfiles), meta=meta)
    return _cache

def padre(t: str) -> str: return t.split(".")[0]

def es_generica(mid: str) -> bool: return _datos()["deg_m"].get(mid, 0) >= GENERICA_DESDE

def mitigaciones_utiles(ms: list[dict], pedidas: bool) -> tuple[list[dict], int]:
    """Quita las genericas salvo que se pidan; si TODAS son genericas deja una (la menos generica) marcada. Devuelve (lista, cuantas se omitieron)."""
    d = _datos()["deg_m"]; esp = [m for m in ms if d.get(m["id"], 0) < GENERICA_DESDE]
    if pedidas: return sorted(ms, key=lambda m: d.get(m["id"], 0)), 0
    if esp: return esp, len(ms) - len(esp)
    return [], len(ms)

def puntajes_grupos(tecnicas: set[str]) -> list[tuple[str, float, int]]:
    """(grupo, cobertura ponderada, coincidencias) de mayor a menor. Cobertura = peso (rareza) de las tecnicas de la cadena que el grupo usa / peso total de la cadena."""
    D = _datos(); T = {padre(t) for t in tecnicas}; idf = lambda t: math.log((D["n"] + 1) / (D["df"].get(t, 0) + 0.5)) + 1.0  # noqa: E731
    total = sum(idf(t) for t in T) or 1.0; out = []
    for g, P in D["perfiles"].items():
        inter = T & P
        if inter: out.append((g, sum(idf(t) for t in inter) / total, len(inter)))
    return sorted(out, key=lambda x: (-x[1], -x[2]))

def atribucion(tecnicas: set[str], n_etapas: int, cobertura=None, margen=None, coincidencias=None) -> dict | None:
    """El grupo que explica la cadena, SOLO si hay cadena y la evidencia es clara; None = no se nombra a nadie."""
    if n_etapas < MIN_ETAPAS or len({padre(t) for t in tecnicas}) < MIN_TECNICAS: return None
    pg = puntajes_grupos(tecnicas)
    if not pg: return None
    g1, s1, c1 = pg[0]; s2 = pg[1][1] if len(pg) > 1 else 0.0
    if s1 >= (COBERTURA_MIN if cobertura is None else cobertura) and s1 - s2 >= (MARGEN_MIN if margen is None else margen) and c1 >= (COINCIDENCIAS_MIN if coincidencias is None else coincidencias):
        return {"id": g1, "nombre": _datos()["meta"][g1]["nombre"], "cobertura": round(s1, 2), "margen": round(s1 - s2, 2), "coincidencias": c1}
    return None
