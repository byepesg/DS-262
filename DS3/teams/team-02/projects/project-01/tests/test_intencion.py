"""Filtro de intencion: la charla no gasta busqueda, las descripciones reales NUNCA se bloquean, y las dudosas son recuperables con «buscar de todos modos»."""
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import api, almacen, buscador, cache, grafo, intencion as I
from tests.test_front_api import CAND, G

R = Path(__file__).resolve().parent.parent
NEG = json.load(open(R / "tests/intencion_negativos.json"))
POS = [x["consulta"] for x in json.load(open(R / "tests/espanol/consultas_operador.json"))] + [x["alerta"] for x in json.load(open(R / "tests/espanol/alertas_deepseek.json"))]

def test_charla_fuera_de_tema_y_ruido_se_bloquean():
    for tipo in ("charla", "fuera_de_tema", "poco_texto"):
        fallos = [t for t in NEG[tipo] if I.clasificar(t)[0] in ("observacion", "tecnica")]
        assert not fallos, (tipo, fallos)

def test_las_descripciones_reales_casi_nunca_se_bloquean():
    bloqueadas = [t for t in POS if I.clasificar(t)[0] not in ("observacion", "tecnica")]
    assert len(bloqueadas) <= 1, bloqueadas                     # medido: 1 de 240 (una consulta con solo «buzones corporativos»)

def test_palabras_cortas_no_se_confunden_con_raices():
    assert I.clasificar("el gato se subió al sofá")[0] != "observacion"          # «su» (sudo) no coincide con «subió»
    assert I.clasificar("cuéntame un cuento")[0] != "observacion"               # «cuenta» no coincide con «cuéntame»
    assert I.clasificar("hola, buenas tardes")[0] == "charla"

def test_ambiguas_solas_son_dudosas_y_las_fuertes_altas():
    assert I.clasificar("mi cuenta bancaria está en rojo") == ("observacion", "dudosa")
    assert I.clasificar("powershell -enc JABz") == ("observacion", "alta")
    assert I.clasificar("Vi muchos logins fallidos desde 10.0.0.5") == ("observacion", "alta")
    assert I.clasificar("¿qué mitiga T1110?") == ("tecnica", "T1110")
    assert I.clasificar("ayuda")[0] == "charla" and I.clasificar("a")[0] == "poco_texto"

def test_es_rapido():
    import time
    t0 = time.perf_counter()
    for _ in range(200):
        for t in POS[:20]: I.clasificar(t)
    assert (time.perf_counter() - t0) / 4000 < 0.002          # < 2 ms por clasificacion (medido ~0,25 ms)

@pytest.fixture
def cl(monkeypatch):
    llamadas = []
    def buscar(q, k): llamadas.append(q); return {"consulta": q, "modelo": "m", "candidatas": [dict(c, puntaje=buscar.top - i * .01) for i, c in enumerate(CAND)], "familias": [], "cache": False}
    buscar.top = 0.8
    monkeypatch.setattr(buscador, "buscar", buscar); monkeypatch.setattr(grafo, "expandir", lambda ids: G)
    monkeypatch.setattr(cache, "limite", lambda u: True); monkeypatch.setattr(almacen, "registrar_turno", lambda *a, **k: "s1"); monkeypatch.setattr(almacen, "auditar", lambda *a, **k: None)
    monkeypatch.setattr(api.llm, "generar", lambda *a: (None, "sin llm en la prueba"))
    c = TestClient(api.app); c.llamadas = llamadas; c.buscar = buscar
    return c

def test_hola_no_busca_ni_devuelve_candidatas(cl):
    for t in ("hola", "ok", "gracias", "a", "dime un chiste"):
        r = cl.post("/chat", json={"consulta": t}).json()
        assert r["modo"] == "regla" and r["candidatas"] == [] and r["respuesta"] and r["intencion"], t
    assert cl.llamadas == []                                    # ni una busqueda (ni un embedding) gastada

def test_id_de_tecnica_da_su_contexto_sin_buscar(cl):
    r = cl.post("/chat", json={"consulta": "¿qué mitiga T1110?"}).json()
    assert r["intencion"] == "tecnica" and r["tecnica"] == "T1110" and "Mitigaciones" in r["respuesta"] and cl.llamadas == []
    assert cl.post("/chat", json={"consulta": "¿qué mitiga T9999?"}).json()["intencion"] == "tecnica_desconocida"

def test_dudosa_con_puntaje_bajo_se_rechaza_pero_se_puede_forzar(cl):
    cl.buscar.top = 0.30
    r = cl.post("/chat", json={"consulta": "mi cuenta bancaria está en rojo este mes"}).json()
    assert r["intencion"] == "dudosa_baja" and r["candidatas"] == [] and r["puede_forzar"] is True
    f = cl.post("/chat", json={"consulta": "mi cuenta bancaria está en rojo este mes", "forzar": True}).json()
    assert f["candidatas"] and f["confianza"] == "baja"           # con «de todos modos» se ve lo que hay, avisando que no encaja bien

def test_dudosa_con_buen_puntaje_pasa_y_alta_baja_se_marca(cl):
    cl.buscar.top = 0.55
    r = cl.post("/chat", json={"consulta": "vi un proceso raro con la cuenta del usuario"}).json()
    assert r["candidatas"] and r["confianza"] == "normal"
    cl.buscar.top = 0.30
    a = cl.post("/chat", json={"consulta": "powershell -enc JABzAGUAYwByAGUAdA"}).json()
    assert a["candidatas"] and a["confianza"] == "baja" and "pistas" in a["aviso_confianza"]


def test_pregunta_detecta_lo_que_se_pide():
    from app import relevancia as V
    assert V.pregunta("qué grupos usan T1110") == {"grupos"} and "mitigaciones" in V.pregunta("cómo lo mitigo") and V.pregunta("vi un proceso raro") == set()

def test_mitigaciones_genericas_se_omiten_salvo_que_se_pidan():
    from app import relevancia as V
    ms = [{"id": "M1018", "nombre": "User Account Management"}, {"id": "M1049", "nombre": "Antivirus/Antimalware"}]
    util, om = V.mitigaciones_utiles(ms, False); assert [m["id"] for m in util] == ["M1049"] and om == 1
    todo, _ = V.mitigaciones_utiles(ms, True); assert {m["id"] for m in todo} == {"M1018", "M1049"} and todo[0]["id"] == "M1049"      # la mas especifica primero
    assert V.mitigaciones_utiles([ms[0]], False) == ([], 1)

def test_no_se_atribuye_con_cadena_corta_ni_sin_certeza():
    from app import relevancia as V
    assert V.atribucion({"T1110", "T1078", "T1098"}, 3) is None and V.atribucion({"T1110"} | {f"T10{i}" for i in range(20, 40)}, 2) is None     # pocas tecnicas o pocas etapas


def test_que_es_una_tecnica_describe_y_no_da_mitigaciones(cl, monkeypatch):
    monkeypatch.setattr(api.llm, "describir_tecnica", lambda *a: None)          # sin LLM: texto oficial de MITRE
    r = cl.post("/chat", json={"consulta": "qué es T1110"}).json()
    assert r["intencion"] == "tecnica" and "T1110 Brute Force" in r["respuesta"] and "Acceso a credenciales" in r["respuesta"] and "Mitigaciones" not in r["respuesta"]
    assert "Adversaries may use brute force" in r["respuesta"] and r["sugerencias"] == ["¿Qué la mitiga?", "¿Qué grupos la usan?"] and cl.llamadas == []

def test_seguimiento_usa_la_tecnica_de_antes(cl, monkeypatch):
    monkeypatch.setattr(api.llm, "describir_tecnica", lambda *a: "Resumen en español.")
    d = cl.post("/chat", json={"consulta": "pero describimela", "tecnica_contexto": "T1110"}).json()
    assert d["tecnica"] == "T1110" and "Resumen en español." in d["respuesta"]
    m = cl.post("/chat", json={"consulta": "y las mitigaciones", "tecnica_contexto": "T1110"}).json()
    assert "Mitigaciones:" in m["respuesta"] and m["sugerencias"] == ["¿Qué grupos la usan?"]
    sin = cl.post("/chat", json={"consulta": "pero describimela"}).json()
    assert sin["intencion"] == "charla:referencia" and "T1110" in sin["respuesta"] and cl.llamadas == []
    nueva = cl.post("/chat", json={"consulta": "vi un proceso raro con la cuenta del usuario", "tecnica_contexto": "T1110"}).json()
    assert nueva.get("tecnica") is None                                             # describe algo nuevo: no es una referencia
