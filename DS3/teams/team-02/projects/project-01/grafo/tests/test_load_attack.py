from load_attack import build_graph_data, external_id, is_excluded


def attack_pattern(stix_id, attack_id, name, tactic_shortname=None, subtechnique=False,
                    revoked=False, deprecated=False):
    return {
        "id": stix_id,
        "type": "attack-pattern",
        "name": name,
        "revoked": revoked,
        "x_mitre_deprecated": deprecated,
        "x_mitre_is_subtechnique": subtechnique,
        "x_mitre_platforms": ["Windows"],
        "description": "",
        "external_references": [{"source_name": "mitre-attack", "external_id": attack_id}],
        "kill_chain_phases": (
            [{"kill_chain_name": "mitre-attack", "phase_name": tactic_shortname}]
            if tactic_shortname else []
        ),
    }


def tactic(stix_id, attack_id, name, shortname):
    return {
        "id": stix_id,
        "type": "x-mitre-tactic",
        "name": name,
        "x_mitre_shortname": shortname,
        "external_references": [{"source_name": "mitre-attack", "external_id": attack_id}],
    }


def intrusion_set(stix_id, attack_id, name, revoked=False, deprecated=False):
    return {
        "id": stix_id,
        "type": "intrusion-set",
        "name": name,
        "revoked": revoked,
        "x_mitre_deprecated": deprecated,
        "aliases": [name],
        "external_references": [{"source_name": "mitre-attack", "external_id": attack_id}],
    }


def software(stix_id, attack_id, name, kind="malware"):
    return {
        "id": stix_id,
        "type": kind,
        "name": name,
        "external_references": [{"source_name": "mitre-attack", "external_id": attack_id}],
    }


def mitigation(stix_id, attack_id, name):
    return {
        "id": stix_id,
        "type": "course-of-action",
        "name": name,
        "external_references": [{"source_name": "mitre-attack", "external_id": attack_id}],
    }


_rel_counter = 0


def relationship(rel_type, source_ref, target_ref):
    global _rel_counter
    _rel_counter += 1
    return {
        "id": f"relationship--{_rel_counter}",
        "type": "relationship",
        "relationship_type": rel_type,
        "source_ref": source_ref,
        "target_ref": target_ref,
    }


def build_sample_bundle():
    return [
        tactic("x-mitre-tactic--ta1", "TA0001", "Initial Access", "initial-access"),
        attack_pattern("attack-pattern--t1", "T1001", "Técnica base", tactic_shortname="initial-access"),
        attack_pattern(
            "attack-pattern--t1-001", "T1001.001", "Sub-técnica",
            tactic_shortname="initial-access", subtechnique=True,
        ),
        attack_pattern(
            "attack-pattern--revoked", "T9999", "Técnica revocada", revoked=True,
        ),
        intrusion_set("intrusion-set--g1", "G0001", "Grupo Uno"),
        software("malware--s1", "S0001", "Malware Uno", kind="malware"),
        mitigation("course-of-action--m1", "M0001", "Mitigación Uno"),
        relationship("subtechnique-of", "attack-pattern--t1-001", "attack-pattern--t1"),
        relationship("uses", "intrusion-set--g1", "attack-pattern--t1"),
        relationship("uses", "intrusion-set--g1", "malware--s1"),
        relationship("uses", "malware--s1", "attack-pattern--t1-001"),
        relationship("mitigates", "course-of-action--m1", "attack-pattern--t1"),
        relationship("uses", "intrusion-set--g1", "attack-pattern--revoked"),
    ]


def test_external_id_reads_mitre_attack_reference():
    obj = {"external_references": [{"source_name": "mitre-attack", "external_id": "T1001"}]}
    assert external_id(obj) == "T1001"


def test_external_id_missing_returns_none():
    assert external_id({"external_references": []}) is None


def test_is_excluded_revoked_or_deprecated():
    assert is_excluded({"revoked": True}) is True
    assert is_excluded({"x_mitre_deprecated": True}) is True
    assert is_excluded({}) is False


def test_revoked_technique_is_dropped_entirely():
    data = build_graph_data(build_sample_bundle())
    ids = {t["id"] for t in data["techniques"]}
    assert "T9999" not in ids


def test_relationship_pointing_at_excluded_object_is_dropped():
    data = build_graph_data(build_sample_bundle())
    assert all(u["technique"] != "T9999" for u in data["uses"])


def test_belongs_to_matches_tactic_by_shortname():
    data = build_graph_data(build_sample_bundle())
    assert {"technique": "T1001", "tactic": "TA0001"} in data["belongs_to"]
    assert {"technique": "T1001.001", "tactic": "TA0001"} in data["belongs_to"]


def test_subtechnique_of_points_to_parent():
    data = build_graph_data(build_sample_bundle())
    assert data["subtechnique_of"] == [{"sub": "T1001.001", "parent": "T1001"}]


def test_uses_includes_group_and_software_as_actors():
    data = build_graph_data(build_sample_bundle())
    assert {"actor": "G0001", "technique": "T1001"} in data["uses"]
    assert {"actor": "S0001", "technique": "T1001.001"} in data["uses"]


def test_uses_software_is_separated_from_uses_technique():
    data = build_graph_data(build_sample_bundle())
    assert data["uses_software"] == [{"group": "G0001", "software": "S0001"}]
    assert all(u["technique"] != "S0001" for u in data["uses"])


def test_mitigates_direction_is_inverted():
    data = build_graph_data(build_sample_bundle())
    assert data["mitigated_by"] == [{"technique": "T1001", "mitigation": "M0001"}]
