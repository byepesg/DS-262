"""Autocompletado con el Trie propio (aegis.ds). Se construye una vez con los nombres e IDs de ATT&CK 20.1 (tecnicas, grupos, software, mitigaciones)."""
import json
from aegis.ds import Trie
from . import config as C

_trie: Trie | None = None

def _construir() -> Trie:
    t = Trie()
    stix = json.loads((C.RAIZ / "data/raw/enterprise-attack-20.1.json").read_text())["objects"]
    tipos = {"attack-pattern": "tecnica", "intrusion-set": "grupo", "malware": "software", "tool": "software", "course-of-action": "mitigacion"}
    for o in stix:
        tipo = tipos.get(o.get("type"))
        if not tipo or o.get("revoked") or o.get("x_mitre_deprecated"): continue
        ext = next((r["external_id"] for r in o.get("external_references", []) if r.get("source_name") == "mitre-attack"), None)
        if not ext: continue
        carga = {"id": ext, "nombre": o["name"], "tipo": tipo}
        t.insert(o["name"], carga); t.insert(ext, carga)           # se encuentra por nombre y por ID
    return t

def autocompletar(prefijo: str, limite: int = 8) -> list[dict]:
    global _trie
    if _trie is None: _trie = _construir()
    vistos, out = set(), []
    for texto, carga in _trie.autocomplete(prefijo, limite * 3):    # se piden de mas: nombre e ID de una misma entidad cuentan una sola vez
        if carga["id"] in vistos: continue
        vistos.add(carga["id"]); out.append({"texto": texto, **carga})
        if len(out) >= limite: break
    return out
