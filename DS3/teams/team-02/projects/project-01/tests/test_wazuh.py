import hashlib, hmac, json
from datetime import timezone
import httpx
import pytest
from app import wazuh

VAL = {"T1059.001", "T1003.001", "T1053.005"}
def alerta(**kw):
    a = {"timestamp": "2026-11-27T10:00:00.123+0000", "id": "1700000000.1", "agent": {"name": "srv1"}, "full_log": "log x",
         "rule": {"id": "100200", "level": 10, "description": "PowerShell encoded command", "mitre": {"id": ["T1059.001"]}}}
    a.update(kw); return a

def test_normaliza_4x():
    h = wazuh.normalizar(alerta(), "t", validas=VAL)
    assert h["tecnicas_wazuh"] == ["T1059.001"] and h["nivel"] == 10 and h["agente"] == "srv1" and h["fecha"].tzinfo is not None and h["fecha"].year == 2026

def test_tecnica_invalida_se_descarta():
    a = alerta(); a["rule"]["mitre"]["id"] = ["T9999", "t1003.001", "basura"]
    h = wazuh.normalizar(a, validas=VAL)
    assert h["tecnicas_wazuh"] == ["T1003.001"] and set(h["tecnicas_descartadas"]) == {"T9999", "BASURA"}

def test_mitre_como_cadena_y_sin_mitre():
    a = alerta(); a["rule"]["mitre"] = {"id": "T1053.005"}
    assert wazuh.normalizar(a, validas=VAL)["tecnicas_wazuh"] == ["T1053.005"]
    a = alerta(); del a["rule"]["mitre"]
    assert wazuh.normalizar(a, validas=VAL)["tecnicas_wazuh"] == []

def test_inutil_devuelve_none_y_id_estable_sin_id():
    assert wazuh.normalizar({"foo": 1}, validas=VAL) is None
    a = alerta(); del a["id"]
    assert wazuh.normalizar(a, validas=VAL)["wazuh_finding_id"] == wazuh.normalizar(a, validas=VAL)["wazuh_finding_id"]

def test_nivel_y_cve_y_cvss():
    a = alerta(); a["rule"]["level"] = 99; a["data"] = {"vulnerability": {"cve": "cve-2024-1234", "cvss": {"cvss3": {"base_score": "9.8"}}}}
    h = wazuh.normalizar(a, validas=VAL)
    assert h["nivel"] == 15 and h["cve_ids"] == ["CVE-2024-1234"] and h["cvss"] == 9.8
    a["data"]["vulnerability"]["cvss"]["cvss3"]["base_score"] = "45"
    assert wazuh.normalizar(a, validas=VAL)["cvss"] is None

def test_campos_wcs_configurables():
    a = {"@timestamp": "2026-11-27T10:00:00Z", "event": {"id": "e1", "severity": 7}, "message": "algo", "threat": {"technique": {"id": ["T1003.001"]}}, "host": {"name": "h"}}
    h = wazuh.normalizar(a, validas=VAL)
    assert h["tecnicas_wazuh"] == ["T1003.001"] and h["nivel"] == 7 and h["wazuh_finding_id"] == "e1"
    h2 = wazuh.normalizar({"x": {"t": "T1059.001"}, "rule": {"description": "d"}}, campos={"mitre": ["x.t"]}, validas=VAL)
    assert h2["tecnicas_wazuh"] == ["T1059.001"]

def test_puntaje():
    assert wazuh.puntaje({"nivel": 15}) == 100 and wazuh.puntaje({"nivel": 0}) == 0
    assert wazuh.puntaje({"nivel": 15, "cvss": 5.0}) == 75

def test_firma():
    cuerpo = b'{"a":1}'; f = "sha256=" + hmac.new(b"s", cuerpo, hashlib.sha256).hexdigest()
    assert wazuh.verificar_firma("s", cuerpo, f)
    assert not wazuh.verificar_firma("s", cuerpo + b" ", f) and not wazuh.verificar_firma("otro", cuerpo, f)
    assert not wazuh.verificar_firma("s", cuerpo, None) and not wazuh.verificar_firma("", cuerpo, f) and not wazuh.verificar_firma("s", cuerpo, "x")

def ingestor(guardadas, **kw):
    def g(h):
        if h["wazuh_finding_id"] in {x["wazuh_finding_id"] for x in guardadas}: return False
        guardadas.append(h); return True
    return wazuh.Ingestor(g, validas=VAL, **kw)

def test_prioridad_por_urgencia_y_duplicados():
    out = []; ing = ingestor(out, buscar_semantico=None)
    for i, nv in enumerate([4, 14, 8]):
        a = alerta(id=f"i{i}"); a["rule"]["level"] = nv; ing.recibir(a, "t")
    a = alerta(id="i1"); a["rule"]["level"] = 14; ing.recibir(a, "t")          # duplicada
    ing.procesar()
    assert [h["nivel"] for h in out] == [14, 8, 4] and ing.stats["duplicadas"] == 1 and ing.stats["tecnica_wazuh"] == 3

def test_nivel_minimo_y_lote_devuelve_sobrantes():
    out = []; ing = ingestor(out, nivel_min=5)
    for i, nv in enumerate([2, 6, 9, 12]):
        a = alerta(id=f"i{i}"); a["rule"]["level"] = nv; ing.recibir(a, "t")
    assert ing.stats["ignoradas_nivel"] == 1
    ing.procesar(max_n=1); assert [h["nivel"] for h in out] == [12]
    ing.procesar(); assert [h["nivel"] for h in out] == [12, 9, 6]             # los sobrantes no se pierden

def test_semantico_solo_si_falta_mitre_y_respeta_tope():
    out, llamadas = [], []
    def sem(t): llamadas.append(t); return ["T1003.001", "T1059.001"]
    ing = ingestor(out, buscar_semantico=sem, tope_semantico=2)
    for i in range(4):
        a = alerta(id=f"s{i}"); del a["rule"]["mitre"]; ing.recibir(a, "t")
    con = alerta(id="c"); ing.recibir(con, "t")
    ing.procesar()
    assert len(llamadas) == 2 and ing.stats["tecnica_semantica"] == 2 and ing.stats["sin_tecnica"] == 2 and ing.stats["tecnica_wazuh"] == 1
    sem_h = [h for h in out if h["tecnica_origen"] == "aegis-semantico"][0]
    assert sem_h["tecnica_id"] == "T1003.001"

def test_semantico_que_falla_no_rompe():
    out = []
    def malo(t): raise RuntimeError("modal caido")
    ing = ingestor(out, buscar_semantico=malo); a = alerta(); del a["rule"]["mitre"]; ing.recibir(a, "t"); ing.procesar()
    assert ing.stats["errores_semantica"] == 1 and out[0]["tecnica_id"] is None

def test_archivo_incremental_parcial_rotacion(tmp_path):
    f = tmp_path / "alerts.json"; est = wazuh.Estado(tmp_path / "est.json"); src = wazuh.FuenteArchivo(f, est)
    f.write_text(json.dumps({"a": 1}) + "\nbasura no json\n" + '{"b": 2')
    assert src.leer() == [{"a": 1}] and src.invalidas == 1                       # la linea a medias queda para despues
    with open(f, "a") as fh: fh.write("}\n" + json.dumps({"c": 3}) + "\n")
    assert src.leer() == [{"b": 2}, {"c": 3}] and src.leer() == []
    f.unlink(); f.write_text(json.dumps({"nuevo": 1}) + "\n")                    # rotado: otro archivo, mas corto
    assert src.leer() == [{"nuevo": 1}]

def test_archivo_inexistente_error_limpio(tmp_path):
    with pytest.raises(wazuh.FuenteError): wazuh.FuenteArchivo(tmp_path / "no.json").leer()

def _cliente(manejador): return httpx.Client(base_url="https://idx:9200", transport=httpx.MockTransport(manejador))

def test_indexer_paginacion_estado_y_vistos(tmp_path):
    est = wazuh.Estado(tmp_path / "e.json"); cuerpos = []
    docs = [{"_id": f"d{i}", "_source": {"timestamp": f"2026-11-27T10:00:0{i}Z", "rule": {"description": "x"}}, "sort": [i, i]} for i in range(5)]
    def m(req):
        c = json.loads(req.content); cuerpos.append(c)
        ya = c.get("search_after"); desde = (ya[0] + 1) if ya else 0
        gte = c["query"].get("range", {}).get("timestamp", {}).get("gte")            # el indexer real aplica el filtro de rango
        pool = [d for d in docs if not gte or d["_source"]["timestamp"] >= gte]
        return httpx.Response(200, json={"hits": {"hits": [d for d in pool if d["sort"][0] >= desde][:2]}})
    src = wazuh.FuenteIndexer("https://idx:9200", cliente=_cliente(m), tam=2, estado=est, campo_tiempo="timestamp")
    r = src.leer(); assert [x["id"] for x in r] == ["d0", "d1", "d2", "d3", "d4"] and len(cuerpos) == 3
    assert est.leer()["indexer"]["ts"] == "2026-11-27T10:00:04Z"
    r2 = src.leer(); assert r2 == []                                              # gte + vistos: el ultimo evento no se repite
    assert "range" in cuerpos[-1]["query"]

@pytest.mark.parametrize("codigo", [401, 403, 500])
def test_indexer_errores_sin_filtrar_credenciales(codigo):
    src = wazuh.FuenteIndexer("https://idx:9200", usuario="admin", contrasena="SECRETA", cliente=_cliente(lambda r: httpx.Response(codigo)))
    with pytest.raises(wazuh.FuenteError) as e: src.leer()
    assert "SECRETA" not in str(e.value) and str(codigo) in str(e.value)

def test_indexer_sin_conexion():
    def m(req): raise httpx.ConnectError("https://admin:SECRETA@idx")
    with pytest.raises(wazuh.FuenteError) as e: wazuh.FuenteIndexer("https://idx", cliente=_cliente(m)).leer()
    assert "SECRETA" not in str(e.value)

def test_estado_corrupto_y_construir_fuente(tmp_path, monkeypatch):
    (tmp_path / "e.json").write_text("{roto"); est = wazuh.Estado(tmp_path / "e.json"); assert est.leer() == {}
    monkeypatch.setenv("AEGIS_WAZUH_FUENTE", "ninguna"); assert wazuh.construir_fuente(est) is None
    monkeypatch.setenv("AEGIS_WAZUH_FUENTE", "indexer"); monkeypatch.delenv("AEGIS_WAZUH_INDEXER_URL", raising=False)
    with pytest.raises(wazuh.FuenteError): wazuh.construir_fuente(est)
    monkeypatch.setenv("AEGIS_WAZUH_INDEXER_URL", "https://x:9200"); assert isinstance(wazuh.construir_fuente(est), wazuh.FuenteIndexer)
    monkeypatch.setenv("AEGIS_WAZUH_FUENTE", "archivo"); assert isinstance(wazuh.construir_fuente(est), wazuh.FuenteArchivo)


# ---- Wazuh 5.0: documentos REALES (findings del laboratorio, indice wazuh-findings-v5-*) ----
def _reales():
    return json.load(open(__import__("pathlib").Path(__file__).parent / "findings_wazuh5_reales.json"))

def test_findings_reales_5_0_se_normalizan():
    docs = _reales(); assert docs
    for d in docs:
        h = wazuh.normalizar(d, "real", validas=VAL | {"T1110", "T1078"})
        assert h is not None and h["descripcion"] and h["regla_id"] and h["tecnicas_wazuh"] == [t for t in d["wazuh"]["rule"]["mitre"]["technique"]["id"] if t in VAL | {"T1110", "T1078"}]
        assert h["nivel"] == wazuh.NIVELES_5X[d["wazuh"]["rule"]["level"]] and h["tacticas"] == d["wazuh"]["rule"]["mitre"]["tactic"]["id"]
        assert h["ip"] == d["source"]["ip"] and h["usuario"] == d["user"]["name"] and h["integracion"] == "ledger-web" and h["fecha"].year == 2026 and h["wazuh_finding_id"] == d["id"]

def test_etiquetas_de_nivel_5x_y_puntaje():
    base = {"wazuh": {"rule": {"title": "x", "id": "r"}}}
    niveles = {}
    for etiqueta in ("informational", "low", "medium", "high", "critical"):
        d = {"wazuh": {"rule": {"title": "x", "id": "r", "level": etiqueta.upper()}}}; niveles[etiqueta] = wazuh.normalizar(d, validas=VAL)["nivel"]
    assert list(niveles.values()) == sorted(niveles.values()) and niveles["critical"] > niveles["high"] > niveles["medium"]
    assert wazuh.puntaje({"nivel": niveles["critical"]}) > wazuh.puntaje({"nivel": niveles["informational"]})

def test_claves_planas_con_puntos():
    d = {"wazuh.rule.title": "plano", "wazuh.rule.level": "high", "@timestamp": "2026-11-27T10:00:00Z"}
    h = wazuh.normalizar(d, validas=VAL); assert h["descripcion"] == "plano" and h["nivel"] == wazuh.NIVELES_5X["high"]
