#!/usr/bin/env python3
"""Crea la coleccion de Qdrant con los vectores de DOCUMENTO (706 tecnicas, texto enriquecido embebido con el 4B base) y su payload desde ATT&CK 20.1. Idempotente (recrea los puntos).
Uso: .venv/bin/python -I -m app.indexar            (variables: AEGIS_MODELO, AEGIS_COLECCION)"""
import json
import numpy as np
from qdrant_client import QdrantClient, models
from . import config as C

def payloads() -> dict:
    stix = json.loads((C.RAIZ / "data/raw/enterprise-attack-20.1.json").read_text())["objects"]
    por_stix = {o["id"]: o for o in stix}; tact = {o["x_mitre_shortname"]: o["name"] for o in stix if o["type"] == "x-mitre-tactic"}
    ext = lambda o: next((r["external_id"] for r in o.get("external_references", []) if r.get("source_name") == "mitre-attack"), None)  # noqa: E731
    vivo = lambda o: not o.get("revoked") and not o.get("x_mitre_deprecated")  # noqa: E731
    id_de = {o["id"]: ext(o) for o in stix if o["type"] == "attack-pattern" and vivo(o)}
    padre = {id_de[r["source_ref"]]: id_de.get(r["target_ref"]) for r in stix if r["type"] == "relationship" and r["relationship_type"] == "subtechnique-of" and r["source_ref"] in id_de}
    out = {}
    for o in stix:
        if o["type"] != "attack-pattern" or not vivo(o): continue
        e = ext(o); fases = [f["phase_name"] for f in o.get("kill_chain_phases", []) if f.get("kill_chain_name") == "mitre-attack"]
        out[e] = {"entity_id": e, "nombre": o["name"], "tacticas": fases, "tacticas_nombre": [tact.get(f, f) for f in fases], "plataformas": o.get("x_mitre_platforms", []),
                  "es_subtecnica": bool(o.get("x_mitre_is_subtechnique")), "padre": padre.get(e), "descripcion": " ".join(o.get("description", "").split()[:60]), "fuente": "MITRE ATT&CK Enterprise v20.1"}
    return out

def main() -> None:
    ents = json.load(open(C.RAIZ / "colab/bundle_q/ents.json")); V = np.load(C.RAIZ / f"data/ft/{C.MODELO}/E_enr.npy"); P = payloads()
    assert len(ents) == V.shape[0] == 706 and set(ents) == set(P), "ents, vectores y payloads no coinciden"
    q = QdrantClient(url=C.QDRANT_URL, api_key=C.secreto("qdrant_api_key.txt", "QDRANT_API_KEY"))
    if q.collection_exists(C.COLECCION): q.delete_collection(C.COLECCION)
    q.create_collection(C.COLECCION, vectors_config=models.VectorParams(size=V.shape[1], distance=models.Distance.COSINE))
    for campo, tipo in (("entity_id", "keyword"), ("tacticas", "keyword"), ("es_subtecnica", "bool"), ("padre", "keyword")):
        q.create_payload_index(C.COLECCION, campo, field_schema=tipo)
    q.upsert(C.COLECCION, points=[models.PointStruct(id=i, vector=V[i].tolist(), payload=P[e]) for i, e in enumerate(ents)], wait=True)
    info = q.get_collection(C.COLECCION)
    print(f"coleccion {C.COLECCION}: {info.points_count} puntos, dim {V.shape[1]}, modelo de documentos {C.MODELO}")
    q.set_payload  # noqa: B018

if __name__ == "__main__":
    main()
