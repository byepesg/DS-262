#!/usr/bin/env python3
"""Pasos 1 y 2: STIX de ATT&CK -> fragmentos listos para embeber (JSONL). No usa red ni Gemini.

Uso:  python3 -I vector/extraer.py [ruta_stix] [ruta_salida]
Salida: una linea JSON por fragmento con punto_id, entity_id, tipo, n_fragmento, nombre, texto, fuente.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from ids import normalizar_id, punto_id  # noqa: E402

RAIZ = Path(__file__).parent.parent
ENTRADA = RAIZ / "data" / "raw" / "enterprise-attack-20.1.json"
SALIDA = RAIZ / "data" / "chunks_attack.jsonl"
MAX_PALABRAS = 300          # tamano maximo de un fragmento (ajustar tras verificar busquedas)

TIPO_STIX = {"attack-pattern": "Technique", "course-of-action": "Mitigation"}


def limpiar(txt: str) -> str:
    txt = re.sub(r"\(Citation:[^)]*\)", "", txt)             # citas internas de ATT&CK
    txt = re.sub(r"\[([^\]]+)\]\(https?://[^)]*\)", r"\1", txt)  # [texto](url) -> texto
    txt = re.sub(r"</?code>", "", txt)
    txt = re.sub(r"[ \t]+", " ", txt)
    return re.sub(r"\n{3,}", "\n\n", txt).strip()


def id_attack(obj: dict) -> str | None:
    for ref in obj.get("external_references", []):
        if ref.get("source_name") == "mitre-attack" and ref.get("external_id"):
            return ref["external_id"]
    return None


def partir(texto: str, max_palabras: int) -> list[str]:
    """Junta parrafos hasta max_palabras; un parrafo gigante se corta por oraciones."""
    piezas = []
    for p in [x.strip() for x in texto.split("\n\n") if x.strip()]:
        if len(p.split()) <= max_palabras:
            piezas.append(p)
        else:
            piezas += re.split(r"(?<=[.!?])\s+", p)
    out, actual = [], []
    for p in piezas:
        if actual and len(" ".join(actual + [p]).split()) > max_palabras:
            out.append(" ".join(actual)); actual = []
        actual.append(p)
    if actual:
        out.append(" ".join(actual))
    return out


def tacticas_stix(objs: list[dict]) -> dict:
    """shortname -> {id, nombre, descripcion}, solo tacticas vigentes. Se lee del STIX: ATT&CK las reorganiza entre versiones."""
    out = {}
    for o in objs:
        if o["type"] == "x-mitre-tactic" and not o.get("revoked") and not o.get("x_mitre_deprecated"):
            out[o["x_mitre_shortname"]] = {"id": id_attack(o), "nombre": o["name"],
                                           "descripcion": limpiar(o.get("description", ""))}
    return out


def main(entrada: Path, salida: Path) -> int:
    objs = json.loads(entrada.read_text())["objects"]
    tacticas = tacticas_stix(objs)
    (salida.parent / "tacticas.json").write_text(json.dumps(tacticas, ensure_ascii=False, indent=1))
    stats, descartes, entidades = Counter(), Counter(), Counter()
    salida.parent.mkdir(parents=True, exist_ok=True)
    vistos = set()
    with salida.open("w") as f:
        for o in objs:
            tipo = TIPO_STIX.get(o["type"])
            if not tipo:
                continue
            if o.get("revoked"):
                descartes["revocada"] += 1; continue
            if o.get("x_mitre_deprecated"):
                descartes["deprecada"] += 1; continue
            bruto = id_attack(o)
            if not bruto:
                descartes["sin_id"] += 1; continue
            try:
                eid = normalizar_id(tipo, bruto)
            except ValueError as e:
                descartes["id_invalido"] += 1; print("  aviso:", e); continue
            if eid in vistos:
                descartes["duplicada"] += 1; continue
            vistos.add(eid)
            desc = limpiar(o.get("description", ""))
            if not desc:
                descartes["sin_descripcion"] += 1; continue
            nombre = o["name"]
            fases = sorted({k["phase_name"] for k in o.get("kill_chain_phases", [])
                            if k.get("kill_chain_name") == "mitre-attack" and k["phase_name"] in tacticas})
            entidades[tipo] += 1
            for n, trozo in enumerate(partir(desc, MAX_PALABRAS)):
                f.write(json.dumps({
                    "punto_id": punto_id(tipo, eid, n),
                    "entity_id": eid, "tipo": tipo, "n_fragmento": n, "nombre": nombre,
                    # el id y el nombre van dentro del texto: asi la busqueda por palabras clave (T1021, PsExec) acierta
                    "texto": f"{eid} {nombre}. {trozo}",
                    "fuente": "MITRE ATT&CK Enterprise v20.1",
                    "tacticas": fases,          # solo tecnicas; mitigaciones = []
                }, ensure_ascii=False) + "\n")
                stats[tipo] += 1
    print("entidades por tipo:", dict(entidades))
    print("fragmentos por tipo:", dict(stats))
    print("descartados:", dict(descartes))
    print("salida:", salida)
    return 0


if __name__ == "__main__":
    a = sys.argv[1:]
    sys.exit(main(Path(a[0]) if a else ENTRADA, Path(a[1]) if len(a) > 1 else SALIDA))
