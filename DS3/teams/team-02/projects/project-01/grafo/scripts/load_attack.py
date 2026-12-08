"""Carga MITRE ATT&CK Enterprise (bundle STIX) en Neo4j.

Reglas (ver docs/CONTRATO_IDS.md):
- El id de cada nodo es el external_id oficial de ATT&CK (T1021.002, G0016...),
  nunca el id interno de STIX (attack-pattern--uuid...).
- Se excluye todo objeto con revoked=true o x_mitre_deprecated=true, y
  cualquier relacion que dependa de un objeto excluido.
- "mitigates" en STIX va Mitigation -> Technique; aqui se invierte a
  Technique -[:MITIGATED_BY]-> Mitigation.
- Todo con MERGE: correr el script dos veces no duplica nodos ni relaciones.
"""

import json
import os
import sys

from neo4j import GraphDatabase

ATTACK_SOURCE = "mitre-attack"


def external_id(obj: dict) -> str | None:
    for ref in obj.get("external_references", []):
        if ref.get("source_name") == ATTACK_SOURCE:
            return ref.get("external_id")
    return None


def is_excluded(obj: dict) -> bool:
    return bool(obj.get("revoked")) or bool(obj.get("x_mitre_deprecated"))


def load_bundle(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        bundle = json.load(f)
    return bundle["objects"]


def build_graph_data(objects: list[dict]) -> dict:
    by_stix_id = {o["id"]: o for o in objects if "id" in o}

    tactics, techniques, groups, software, mitigations = [], [], [], [], []
    tactic_shortname_to_id = {}
    valid_ids = set()  # stix id -> True para los objetos que SI entran

    for obj in objects:
        if obj["type"] == "x-mitre-tactic":
            if is_excluded(obj):
                continue
            tid = external_id(obj)
            if not tid:
                continue
            tactics.append({"id": tid, "nombre": obj["name"]})
            tactic_shortname_to_id[obj.get("x_mitre_shortname")] = tid
            valid_ids.add(obj["id"])

        elif obj["type"] == "attack-pattern":
            if is_excluded(obj):
                continue
            tid = external_id(obj)
            if not tid:
                continue
            techniques.append(
                {
                    "id": tid,
                    "nombre": obj["name"],
                    "descripcion": obj.get("description", ""),
                    "plataformas": obj.get("x_mitre_platforms", []),
                    "es_subtecnica": bool(obj.get("x_mitre_is_subtechnique")),
                }
            )
            valid_ids.add(obj["id"])

        elif obj["type"] == "intrusion-set":
            if is_excluded(obj):
                continue
            gid = external_id(obj)
            if not gid:
                continue
            groups.append(
                {
                    "id": gid,
                    "nombre": obj["name"],
                    "alias": obj.get("aliases", []),
                }
            )
            valid_ids.add(obj["id"])

        elif obj["type"] in ("malware", "tool"):
            if is_excluded(obj):
                continue
            sid = external_id(obj)
            if not sid:
                continue
            software.append(
                {
                    "id": sid,
                    "nombre": obj["name"],
                    "tipo": obj["type"],
                }
            )
            valid_ids.add(obj["id"])

        elif obj["type"] == "course-of-action":
            if is_excluded(obj):
                continue
            mid = external_id(obj)
            if not mid:
                continue
            mitigations.append({"id": mid, "nombre": obj["name"]})
            valid_ids.add(obj["id"])

    id_by_stix_id = {
        obj["id"]: external_id(obj) for obj in objects if obj["id"] in valid_ids
    }

    belongs_to = []
    for obj in objects:
        if obj["type"] != "attack-pattern" or obj["id"] not in valid_ids:
            continue
        technique_id = id_by_stix_id[obj["id"]]
        for phase in obj.get("kill_chain_phases", []):
            if phase.get("kill_chain_name") != ATTACK_SOURCE:
                continue
            tactic_id = tactic_shortname_to_id.get(phase.get("phase_name"))
            if tactic_id:
                belongs_to.append({"technique": technique_id, "tactic": tactic_id})

    subtechnique_of, uses, uses_software, mitigated_by = [], [], [], []
    for obj in objects:
        if obj["type"] != "relationship":
            continue
        rel_type = obj["relationship_type"]
        src = by_stix_id.get(obj["source_ref"])
        dst = by_stix_id.get(obj["target_ref"])
        if src is None or dst is None:
            continue
        if obj["source_ref"] not in valid_ids or obj["target_ref"] not in valid_ids:
            continue

        src_id = id_by_stix_id[obj["source_ref"]]
        dst_id = id_by_stix_id[obj["target_ref"]]

        if rel_type == "subtechnique-of" and src["type"] == "attack-pattern" and dst["type"] == "attack-pattern":
            subtechnique_of.append({"sub": src_id, "parent": dst_id})

        elif rel_type == "uses" and src["type"] in ("intrusion-set", "malware", "tool") and dst["type"] == "attack-pattern":
            uses.append({"actor": src_id, "technique": dst_id})

        elif rel_type == "uses" and src["type"] == "intrusion-set" and dst["type"] in ("malware", "tool"):
            uses_software.append({"group": src_id, "software": dst_id})

        elif rel_type == "mitigates" and src["type"] == "course-of-action" and dst["type"] == "attack-pattern":
            # STIX: mitigation -> technique. Invertido: technique -[:MITIGATED_BY]-> mitigation.
            mitigated_by.append({"technique": dst_id, "mitigation": src_id})

    return {
        "tactics": tactics,
        "techniques": techniques,
        "groups": groups,
        "software": software,
        "mitigations": mitigations,
        "belongs_to": belongs_to,
        "subtechnique_of": subtechnique_of,
        "uses": uses,
        "uses_software": uses_software,
        "mitigated_by": mitigated_by,
    }


def ensure_constraints(session):
    for label in ("Tactic", "Technique", "Group", "Software", "Mitigation"):
        session.run(
            f"CREATE CONSTRAINT IF NOT EXISTS FOR (n:{label}) REQUIRE n.id IS UNIQUE"
        )


def merge_nodes(session, label: str, rows: list[dict]) -> None:
    session.run(
        f"""
        UNWIND $rows AS row
        MERGE (n:{label} {{id: row.id}})
        SET n += row
        """,
        rows=rows,
    )


def merge_rels(session, data: dict) -> None:
    session.run(
        """
        UNWIND $rows AS row
        MATCH (t:Technique {id: row.technique})
        MATCH (ta:Tactic {id: row.tactic})
        MERGE (t)-[:BELONGS_TO]->(ta)
        """,
        rows=data["belongs_to"],
    )
    session.run(
        """
        UNWIND $rows AS row
        MATCH (sub:Technique {id: row.sub})
        MATCH (parent:Technique {id: row.parent})
        MERGE (sub)-[:SUBTECHNIQUE_OF]->(parent)
        """,
        rows=data["subtechnique_of"],
    )
    session.run(
        """
        UNWIND $rows AS row
        MATCH (actor {id: row.actor})
        WHERE actor:Group OR actor:Software
        MATCH (t:Technique {id: row.technique})
        MERGE (actor)-[:USES]->(t)
        """,
        rows=data["uses"],
    )
    session.run(
        """
        UNWIND $rows AS row
        MATCH (g:Group {id: row.group})
        MATCH (s:Software {id: row.software})
        MERGE (g)-[:USES]->(s)
        """,
        rows=data["uses_software"],
    )
    session.run(
        """
        UNWIND $rows AS row
        MATCH (t:Technique {id: row.technique})
        MATCH (m:Mitigation {id: row.mitigation})
        MERGE (t)-[:MITIGATED_BY]->(m)
        """,
        rows=data["mitigated_by"],
    )


def get_password() -> str:
    pw_file = os.environ.get("NEO4J_PASSWORD_FILE")
    if pw_file:
        with open(pw_file, encoding="utf-8") as f:
            return f.read().strip()
    return os.environ["NEO4J_PASSWORD"]


def main() -> None:
    stix_path = os.environ.get("ATTACK_STIX_PATH", "/data/enterprise-attack-20.1.json")
    uri = os.environ.get("NEO4J_URI", "bolt://localhost:7687")
    user = os.environ.get("NEO4J_USER", "neo4j")
    password = get_password()

    print(f"Leyendo {stix_path}...")
    objects = load_bundle(stix_path)
    data = build_graph_data(objects)

    for key in ("tactics", "techniques", "groups", "software", "mitigations"):
        print(f"  {key}: {len(data[key])}")
    for key in ("belongs_to", "subtechnique_of", "uses", "uses_software", "mitigated_by"):
        print(f"  {key}: {len(data[key])}")

    driver = GraphDatabase.driver(uri, auth=(user, password))
    try:
        driver.verify_connectivity()
        with driver.session() as session:
            ensure_constraints(session)
            merge_nodes(session, "Tactic", data["tactics"])
            merge_nodes(session, "Technique", data["techniques"])
            merge_nodes(session, "Group", data["groups"])
            merge_nodes(session, "Software", data["software"])
            merge_nodes(session, "Mitigation", data["mitigations"])
            merge_rels(session, data)

            result = session.run(
                """
                MATCH (n) WHERE n:Tactic OR n:Technique OR n:Group OR n:Software OR n:Mitigation
                RETURN labels(n)[0] AS label, count(n) AS total ORDER BY label
                """
            )
            print("Nodos en la base tras la carga:")
            for row in result:
                print(f"  {row['label']}: {row['total']}")
    finally:
        driver.close()

    print("Listo.")


if __name__ == "__main__":
    main()
