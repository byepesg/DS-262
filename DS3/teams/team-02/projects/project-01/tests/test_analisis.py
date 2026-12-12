"""Analisis para el analista: el caso real que se reviso a mano (robo de datos con cuenta comprometida, 4 hallazgos)."""
from app import analisis as A

NT = {"TA0001": "Initial Access", "TA0004": "Privilege Escalation", "TA0009": "Collection", "TA0010": "Exfiltration", "TA0042": "Resource Development", "TA0008": "Lateral Movement"}
NOM = {"T1078.004": "Valid Accounts: Cloud Accounts", "T1098.003": "Additional Cloud Roles", "T1560": "Archive Collected Data", "T1567": "Exfiltration Over Web Service"}
H = [{"fecha": "2026-11-24T10:00:00", "titulo": "Inicio de sesión desde un país nuevo", "tecnica": "T1078.004", "tactica": "TA0001"},
     {"fecha": "2026-11-24T10:05:00", "titulo": "Se otorgó el rol de administrador", "tecnica": "T1098.003", "tactica": "TA0004"},
     {"fecha": "2026-11-24T10:20:00", "titulo": "Compresión de muchos archivos", "tecnica": None, "tactica": None},
     {"fecha": "2026-11-24T10:40:00", "titulo": "Subida grande de datos a un servicio externo", "tecnica": None, "tactica": None}]
INC = {"nivel": "medio", "hallazgos": H, "usuarios": ["jlopez"], "ips": ["203.0.113.77"], "agentes": ["WS-010"]}

def sug(titulo):
    return {"Compresión de muchos archivos": [{"id": "T1586.003", "nombre": "x", "tacticas": ["Resource Development"]}, {"id": "T1560", "nombre": "Archive", "tacticas": ["Collection"]}],
            "Subida grande de datos a un servicio externo": [{"id": "T1567", "nombre": "Exfil", "tacticas": ["Exfiltration"]}]}.get(titulo, [])

def test_historia_completa_por_hallazgo_y_prioridad_alta():
    r = A.analizar(INC, NOM, NT, sug)
    assert [p["tecnica"] for p in r["cadena"]] == ["T1078.004", "T1098.003", "T1560", "T1567"]
    assert [p["tactica"] for p in r["cadena"]] == ["TA0001", "TA0004", "TA0009", "TA0010"]
    assert r["cadena"][2]["origen"] == "sugerida" and r["cadena"][0]["origen"] == "wazuh"
    assert r["prioridad"] == "alta" and "exfiltración" in r["razon_prioridad"] and "puntaje" in r["razon_prioridad"]    # el riesgo calculado era medio y se dice de frente
    assert r["resumen"].startswith("Posible exfiltración de datos con una cuenta posiblemente comprometida")

def test_no_sugiere_tecnicas_previas_al_ataque():
    r = A.analizar(INC, NOM, NT, sug)
    assert "T1586.003" not in [p["tecnica"] for p in r["cadena"]] and all(s["tecnica"] != "T1586.003" for s in r["sugeridas"])

def test_acciones_inmediatas_y_pivotes_con_entidades():
    r = A.analizar(INC, NOM, NT, sug); t = " ".join(a["texto"] for a in r["acciones"])
    assert "Suspende «jlopez»" in t and "Revierte el cambio de rol" in t and "qué se subió" in t and "203.0.113.77" in t
    assert r["acciones"][0]["urgencia"] == 1 and all(a["urgencia"] >= r["acciones"][0]["urgencia"] for a in r["acciones"])
    assert any("203.0.113.77" in b for b in r["buscar"]) and any("«jlopez»" in b for b in r["buscar"])

def test_grupos_solo_con_certeza_y_mitigaciones_utiles():
    g = lambda ids: {"actores": [{"id": "G0016", "nombre": "APT29", "tipo": "grupo"}], "mitigaciones": [{"id": "M1026", "nombre": "Privileged Account Management"}, {"id": "M1032", "nombre": "Multi-factor Authentication"}]}  # noqa: E731
    utiles = lambda ms: ([m for m in ms if m["id"] != "M1026"], 1)  # noqa: E731
    r = A.analizar(INC, NOM, NT, sug, g, atribuir=lambda t, n: {"id": "G0016", "nombre": "APT29", "cobertura": 0.82}, utiles=utiles)["contexto"]
    assert [x["id"] for x in r["grupos"]] == ["G0016"] and "no una atribución" in r["aviso_grupos"] and "82 %" in r["aviso_grupos"]
    assert [m["id"] for m in r["mitigaciones"]] == ["M1032"] and r["mitigaciones_genericas_omitidas"] == 1 and "PREVENIR" in r["aviso_mitigaciones"]
    sin = A.analizar(INC, NOM, NT, sug, g, atribuir=lambda t, n: None)["contexto"]
    assert sin["grupos"] == [] and sin["aviso_grupos"] == ""            # sin certeza no se nombra a nadie

def test_sin_sugerencias_ni_grafo_sigue_funcionando():
    r = A.analizar(INC, NOM, NT)
    assert len(r["cadena"]) == 4 and r["cadena"][2]["tecnica"] is None and r["contexto"]["grupos"] == [] and r["prioridad"] == "media"


def test_sudo_no_se_trata_como_cambio_de_rol_y_la_hora_lleva_dia_si_hay_varios():
    inc = {"nivel": "medio", "usuarios": ["pedro"], "ips": [], "agentes": ["WS"], "hallazgos": [
        {"fecha": "2026-11-23T08:04:00", "titulo": "Uso de sudo", "tecnica": "T1548.003", "tactica": "TA0004"}, {"fecha": "2026-11-24T14:15:00", "titulo": "Enumeración", "tecnica": "T1083", "tactica": "TA0007"}]}
    r = A.analizar(inc, NOM, NT); t = " ".join(a["texto"] for a in r["acciones"])
    assert "Revierte el cambio de rol" not in t and "privilegios elevados" in t
    assert r["cadena"][0]["hora"] == "23/11 08:04" and r["cadena"][1]["hora"] == "24/11 14:15"


def test_cadena_larga_se_agrupa_por_etapa():
    h = [{"fecha": f"2026-11-2{d}T0{i}:00:00", "titulo": f"Enumeración por u{i}", "tecnica": "T1083", "tactica": "TA0007", "usuario": f"u{i}"} for d in (0, 1) for i in range(1, 6)]
    h += [{"fecha": "2026-11-22T09:00:00", "titulo": "Servicio nuevo", "tecnica": "T1543.003", "tactica": "TA0003", "usuario": "svc"}, {"fecha": "2026-11-22T10:00:00", "titulo": "Servicio nuevo", "tecnica": "T1543.003", "tactica": "TA0003", "usuario": "svc"}]
    r = A.analizar({"nivel": "medio", "hallazgos": h, "usuarios": [], "ips": [], "agentes": []}, NOM, {**NT, "TA0007": "Discovery", "TA0003": "Persistence"})
    assert len(r["cadena"]) == 6 and len(r["etapas"]) == 2                                   # 6 pasos distintos, 2 etapas
    e = r["etapas"][0]; assert e["tactica"] == "TA0007" and e["pasos"] == 5 and e["eventos"] == 10 and e["usuarios"] == 5 and e["tecnicas"][0] == {"id": "T1083", "nombre": "", "n": 10}
    assert r["etapas"][1]["eventos"] == 2 and r["etapas"][1]["tecnicas"][0]["id"] == "T1543.003"
    assert r["resumen_cadena"].startswith("6 pasos (12 eventos) en 2 etapas, del ") and all("_u" not in p for p in r["cadena"])
