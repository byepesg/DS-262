"""Ficha de una tecnica de ATT&CK a partir del STIX local (nombre, tacticas, plataformas, descripcion limpia, subtecnicas). Es lo que responde «¿que es T1110?»: texto OFICIAL de MITRE, no inventado."""
from __future__ import annotations

import json
import re

from . import config as C

_cache: dict = {}

def _limpiar(t: str) -> str:
    t = re.sub(r"\(Citation:[^)]*\)", "", t)                       # citas de MITRE
    t = re.sub(r"\[([^\]]+)\]\((?:https?://|[^)]*)[^)]*\)", r"\1", t)  # [texto](enlace) -> texto
    t = re.sub(r"</?code>|<br\s*/?>", "", t)
    return re.sub(r"[ \t]+", " ", t).strip()

def _datos() -> dict:
    if _cache: return _cache
    stix = json.loads((C.RAIZ / "data/raw/enterprise-attack-20.1.json").read_text())["objects"]
    por = {o["id"]: o for o in stix}
    ext = lambda o: next((r["external_id"] for r in o.get("external_references", []) if r.get("source_name") == "mitre-attack"), None)  # noqa: E731
    tac = {o["x_mitre_shortname"]: o["name"] for o in stix if o.get("type") == "x-mitre-tactic"}
    info: dict[str, dict] = {}
    for o in stix:
        if o.get("type") != "attack-pattern" or o.get("revoked") or o.get("x_mitre_deprecated") or not ext(o): continue
        info[ext(o)] = {"id": ext(o), "nombre": o["name"], "descripcion": _limpiar(o.get("description", "")), "tacticas": [tac[p["phase_name"]] for p in o.get("kill_chain_phases", []) if p["phase_name"] in tac],
                        "plataformas": o.get("x_mitre_platforms", []), "es_subtecnica": bool(o.get("x_mitre_is_subtechnique")), "subtecnicas": []}
    for r in stix:
        if r.get("type") == "relationship" and r["relationship_type"] == "subtechnique-of" and not r.get("revoked"):
            s, d = por.get(r["source_ref"]), por.get(r["target_ref"])
            if s and d and ext(s) in info and ext(d) in info: info[ext(d)]["subtecnicas"].append(ext(s))
    _cache.update(info)
    return _cache

def ficha(tid: str) -> dict | None:
    return _datos().get(tid)

def extracto(tid: str, max_car: int = 700) -> str:
    """Primeros parrafos de la descripcion oficial, cortados en una frase completa."""
    f = ficha(tid)
    if not f: return ""
    d = f["descripcion"].split("\n")[0]
    if len(d) <= max_car: return d
    corte = d[:max_car]; i = max(corte.rfind(". "), corte.rfind("; "))
    return (corte[: i + 1] if i > 200 else corte.rstrip() + "…")
