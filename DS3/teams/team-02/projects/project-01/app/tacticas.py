"""Las 15 tacticas de ATT&CK 20.1 en el orden oficial de la matriz (para la tira de la cadena de ataque y para ordenar etapas)."""
import json
from . import config as C

_cache: list[dict] | None = None

def orden() -> list[dict]:
    global _cache
    if _cache is None:
        s = json.loads((C.RAIZ / "data/raw/enterprise-attack-20.1.json").read_text())["objects"]
        por = {o["id"]: o for o in s}
        ext = lambda o: next(x["external_id"] for x in o["external_references"] if x["source_name"] == "mitre-attack")  # noqa: E731
        m = next(o for o in s if o["type"] == "x-mitre-matrix")
        _cache = [{"id": ext(por[r]), "nombre": por[r]["name"]} for r in m["tactic_refs"]]
    return _cache


_tt: dict[str, list[str]] | None = None
def tecnica_tactica() -> dict[str, list[str]]:
    """Tecnica -> ids de sus tacticas (del STIX). Sirve para fabricar consultas nulas coherentes al calibrar el umbral."""
    global _tt
    if _tt is None:
        s = json.loads((C.RAIZ / "data/raw/enterprise-attack-20.1.json").read_text())["objects"]
        ext = lambda o: next((r["external_id"] for r in o.get("external_references", []) if r.get("source_name") == "mitre-attack"), None)  # noqa: E731
        sh = {o["x_mitre_shortname"]: ext(o) for o in s if o.get("type") == "x-mitre-tactic"}
        _tt = {ext(o): [sh[p["phase_name"]] for p in o.get("kill_chain_phases", []) if p["phase_name"] in sh] for o in s
               if o.get("type") == "attack-pattern" and not o.get("revoked") and not o.get("x_mitre_deprecated") and ext(o)}
    return _tt


ES = {"Reconnaissance": "Reconocimiento", "Resource Development": "Desarrollo de recursos", "Initial Access": "Acceso inicial", "Execution": "Ejecución", "Persistence": "Persistencia", "Privilege Escalation": "Escalada de privilegios",
      "Stealth": "Sigilo", "Defense Impairment": "Deterioro de defensas", "Credential Access": "Acceso a credenciales", "Discovery": "Descubrimiento", "Lateral Movement": "Movimiento lateral", "Collection": "Recolección",
      "Command and Control": "Comando y control", "Exfiltration": "Exfiltración", "Impact": "Impacto"}
