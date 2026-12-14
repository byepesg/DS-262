"""Expansion de documentos para el canal de palabras clave (decision documentada en docs/BUSQUEDA_EXPERIMENTOS.md, E3).

A cada tecnica se le agrega, SOLO en su vector disperso (no en el denso, que costaria cuota), texto de dos fuentes de ATT&CK:
  - ejemplos de procedimiento: nombre de cada malware/herramienta que usa la tecnica + como la usa (hasta 400 palabras)
  - estrategias de deteccion: descripcion de los analiticos que la detectan (hasta 150 palabras)
Por que: una alerta menciona herramientas y comportamientos ("PsExec", "svchost", "Mimikatz"), no el nombre oficial
de la tecnica. Esos nombres solo aparecen en los ejemplos de procedimiento.
"""
import json
import re
from collections import defaultdict
from pathlib import Path

RAIZ = Path(__file__).parent.parent
MAX_PROC, MAX_DET = 400, 150
_cache: dict = {}


def limpiar(t: str) -> str:
    t = re.sub(r"\(Citation:[^)]*\)", "", t)
    t = re.sub(r"\[([^\]]+)\]\(https?://[^)]*\)", r"\1", t)
    return re.sub(r"</?code>", "", t)


def recortar(textos: list[str], max_palabras: int) -> str:
    out, n = [], 0
    for t in textos:
        w = t.split()
        if n + len(w) > max_palabras:
            break
        out.append(t); n += len(w)
    return " ".join(out)


def _cargar():
    if _cache:
        return _cache
    stix = json.loads((RAIZ / "data" / "raw" / "enterprise-attack-20.1.json").read_text())["objects"]
    por_id = {o["id"]: o for o in stix}
    tec = {o["id"]: next((r["external_id"] for r in o.get("external_references", []) if r.get("source_name") == "mitre-attack"), None)
           for o in stix if o["type"] == "attack-pattern"}
    vivo = lambda o: o and not o.get("revoked") and not o.get("x_mitre_deprecated")  # noqa: E731
    proc, det = defaultdict(list), defaultdict(list)
    for r in stix:
        if r["type"] != "relationship" or r.get("revoked") or r["target_ref"] not in tec:
            continue
        s = por_id.get(r["source_ref"])
        if r["relationship_type"] == "uses" and s and s["type"] in ("malware", "tool") and vivo(s):
            proc[tec[r["target_ref"]]].append(f"{s['name']} {limpiar(r.get('description', ''))}")
        elif r["relationship_type"] == "detects" and s and vivo(s):
            for a in s.get("x_mitre_analytic_refs", []):
                if a in por_id:
                    det[tec[r["target_ref"]]].append(limpiar(por_id[a].get("description", "")))
    _cache.update(proc=proc, det=det)
    return _cache


def texto_expansion(entity_id: str, max_proc: int = MAX_PROC, max_det: int = MAX_DET) -> str:
    c = _cargar()
    return " ".join(x for x in (recortar(c["proc"].get(entity_id, []), max_proc),
                                recortar(c["det"].get(entity_id, []), max_det)) if x)
