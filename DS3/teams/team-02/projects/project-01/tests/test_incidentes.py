from datetime import datetime, timedelta, timezone
import pytest
from app import incidentes

T0 = datetime(2026, 9, 14, 8, 30, tzinfo=timezone.utc)
def al(i, seg, *, ip="", usuario="", tacticas=(), tec=None, p=40.0, desc="x", fuente="real"):
    return {"wazuh_finding_id": f"id{i}", "fecha": T0 + timedelta(seconds=seg), "ip": ip, "usuario": usuario, "tacticas": list(tacticas), "technique_id": tec, "puntaje": p,
            "descripcion": desc, "agente": "srv", "fuente": fuente, "accion": "a"}

def test_cadena_del_laboratorio_se_une_y_el_senuelo_no():
    fallos = [al(i, i * 2, ip="203.0.113.77", usuario=u, tacticas=["TA0006"], tec="T1110", p=48) for i, u in enumerate(["tomas.vega", "lucia.mora", "marco.diaz", "sara.kim", "jlopez"])]
    rol = al(10, 60, ip="203.0.113.77", usuario="jlopez", tacticas=["TA0004"], tec="T1098", p=73, desc="role change jlopez")
    exp = al(11, 90, ip="203.0.113.77", usuario="jlopez", tacticas=["TA0009"], tec="T1213", p=73)
    senuelo = al(12, 120, ip="198.51.100.20", usuario="ana.ruiz", tacticas=["TA0004"], tec="T1098", p=73)
    inc = incidentes.construir(fallos + [rol, exp, senuelo])
    assert len(inc) == 2
    grande = inc[0]
    assert grande["n_hallazgos"] == 7 and grande["tacticas_en_orden"] == ["TA0006", "TA0004", "TA0009"] and grande["ips"] == ["203.0.113.77"] and "jlopez" in grande["usuarios"]
    assert grande["nivel"] == "critico" and grande["riesgo"] > inc[1]["riesgo"] and inc[1]["usuarios"] == ["ana.ruiz"]
    assert inc[1]["nivel"] == "alto"                                      # el senuelo (un solo hallazgo de severidad alta) no debe ser critico
    assert [t["id"] for t in grande["tecnicas"]] == ["T1110", "T1098", "T1213"] and "Credential Access → Privilege Escalation → Collection" in grande["porque"]

def test_la_ventana_separa_en_el_tiempo():
    inc = incidentes.construir([al(1, 0, ip="1.1.1.1"), al(2, 3 * 24 * 3600, ip="1.1.1.1")])
    assert len(inc) == 2
    assert len(incidentes.construir([al(1, 0, ip="1.1.1.1"), al(2, 3600, ip="1.1.1.1")])) == 1

def test_equipo_o_usuarios_genericos_no_fusionan():
    inc = incidentes.construir([al(1, 0, usuario="root"), al(2, 10, usuario="root"), al(3, 20, usuario="SYSTEM"), al(4, 30, usuario="")])
    assert len(inc) == 4                                                 # root/SYSTEM/vacio no unen: fusionarian equipos enteros

def test_union_transitiva_por_ip_y_usuario():
    inc = incidentes.construir([al(1, 0, ip="9.9.9.9", usuario="a"), al(2, 5, ip="9.9.9.9", usuario="b"), al(3, 9, ip="8.8.8.8", usuario="b")])
    assert len(inc) == 1 and inc[0]["n_hallazgos"] == 3 and inc[0]["ips"] == ["8.8.8.8", "9.9.9.9"]

def test_riesgo_explicable_monotono_y_acotado():
    una, _ = incidentes.riesgo([al(1, 0, p=40)], 1)
    mas_etapas, d = incidentes.riesgo([al(1, 0, p=40)], 3)
    assert mas_etapas == una + 16 and d["etapas_extra"] == 16
    muchas = [al(i, i, p=40) for i in range(1000)]
    rep, d2 = incidentes.riesgo(muchas, 1); assert d2["repeticion"] == incidentes.TOPE_REPETICION and rep == 52          # 100 repeticiones no valen 100 veces
    assert incidentes.riesgo([al(1, 0, p=99)], 15)[0] == 100.0
    assert incidentes.nivel(100) == "critico" and incidentes.nivel(85) == "critico" and incidentes.nivel(84.9) == "alto" and incidentes.nivel(60) == "alto" and incidentes.nivel(30) == "medio" and incidentes.nivel(29.9) == "bajo"

def test_demo_marcado_y_vacio():
    assert incidentes.construir([]) == []
    assert incidentes.construir([al(1, 0, ip="1.1.1.1", fuente="demo-sintetico")])[0]["demo"] is True
    assert incidentes.construir([al(1, 0, ip="1.1.1.1")])[0]["demo"] is False

def test_fechas_sin_zona_horaria_se_tratan_como_utc():
    a = al(1, 0, ip="1.1.1.1"); b = al(2, 10, ip="1.1.1.1"); a["fecha"] = a["fecha"].replace(tzinfo=None)
    assert len(incidentes.construir([a, b])) == 1


def test_fallos_no_se_unen_por_usuario_pero_si_por_ip():
    # dos atacantes distintos adivinan la misma cuenta "ana": no deben fundirse en un incidente
    a = al(1, 0, ip="1.1.1.1", usuario="ana"); a["accion"] = "authentication-failure"
    b = al(2, 60, ip="2.2.2.2", usuario="ana"); b["accion"] = "authentication-failure"
    assert len(incidentes.construir([a, b])) == 2
    c = al(3, 90, ip="1.1.1.1", usuario="zoe"); c["accion"] = "authentication-failure"      # misma IP: si se une
    assert len(incidentes.construir([a, c])) == 1
    # pero una accion donde "ana" es la actora si la une con sus otras acciones
    d = al(4, 120, ip="", usuario="ana"); d["accion"] = "sudo"; e = al(5, 130, ip="", usuario="ana"); e["accion"] = "role_change"
    assert len(incidentes.construir([d, e])) == 1
