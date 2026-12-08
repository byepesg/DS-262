"""app/grafo.py contra un driver falso: comprueba la FORMA de la respuesta (igual a grafo_local) y el respaldo. No prueba Cypher contra una base real."""
from app import grafo, grafo_local

class _R:
    def __init__(s, filas): s.f = filas
    def __iter__(s): return iter(s.f)
    def single(s): return s.f[0] if s.f else None

class _S:
    def __init__(s, resp): s.resp = resp
    def __enter__(s): return s
    def __exit__(s, *a): return False
    def run(s, q, **kw):
        for clave, filas in s.resp.items():
            if q is getattr(grafo, clave): return _R(filas(kw) if callable(filas) else filas)
        raise AssertionError("consulta inesperada")

class _D:
    def __init__(s, resp): s.resp = resp
    def session(s): return _S(s.resp)

def _con(monkeypatch, resp): monkeypatch.setattr(grafo, "_driver", lambda: _D(resp))

BASE = {"Q_EXISTEN": [{"id": "T1059.001"}, {"id": "T1566"}],
        "Q_ACTORES": [{"id": "G0016", "nombre": "APT29", "tipo": "Group", "tecnicas": ["T1059.001", "T1566"], "n": 2}, {"id": "S0154", "nombre": "Cobalt Strike", "tipo": "Software", "tecnicas": ["T1059.001"], "n": 1}],
        "Q_ALCANCE": [{"n": 40}]}

def test_forma_igual_a_grafo_local_con_mitigacion_directa(monkeypatch):
    _con(monkeypatch, {**BASE, "Q_MITIGACIONES": [{"id": "M1049", "nombre": "Antivirus/Antimalware"}]})
    g = grafo.expandir(["T1059.001", "T1566", "T9999"])
    assert set(g) == {"fuente", "tecnica_principal", "actores", "mitigaciones", "ruta_a_mitigacion", "alcance_2_saltos"}
    assert g["tecnica_principal"] == "T1059.001" and g["ruta_a_mitigacion"] is None and g["alcance_2_saltos"] == 41
    assert [a["tipo"] for a in g["actores"]] == ["grupo", "software"] and set(g["actores"][0]) == {"id", "nombre", "tipo", "tecnicas", "n"}
    assert g["mitigaciones"] == [{"id": "M1049", "nombre": "Antivirus/Antimalware"}]
    loc = grafo_local.expandir(["T1059.001", "T1566"])
    assert set(loc) == set(g)                                  # mismas claves: el front no distingue la fuente
    assert set(loc["actores"][0]) == set(g["actores"][0])

def test_ruta_cuando_no_hay_mitigacion_directa(monkeypatch):
    _con(monkeypatch, {**BASE, "Q_MITIGACIONES": [], "Q_RUTA": [{"id": "M1042", "nombre": "Disable or Remove Feature", "costo": 0.7, "camino": ["T1059.001", "T1059", "M1042"]}]})
    g = grafo.expandir(["T1059.001"])
    assert g["ruta_a_mitigacion"] == {"costo": 0.7, "camino": ["T1059.001", "T1059", "M1042"]} and g["mitigaciones"][0]["id"] == "M1042"

def test_sin_tecnicas_conocidas_o_con_error_devuelve_none(monkeypatch):
    _con(monkeypatch, {"Q_EXISTEN": []})
    assert grafo.expandir(["T9999"]) is None
    def roto(): raise ConnectionError("neo4j caido")
    monkeypatch.setattr(grafo, "_driver", roto)
    assert grafo.expandir(["T1059.001"]) is None
