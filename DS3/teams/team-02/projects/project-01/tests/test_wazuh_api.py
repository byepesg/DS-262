import hashlib, hmac, json, os, subprocess, sys
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from app import api, almacen, wazuh

def firmado(cuerpo: bytes, sec="s3creto"): return {"X-AEGIS-Firma": "sha256=" + hmac.new(sec.encode(), cuerpo, hashlib.sha256).hexdigest(), "Content-Type": "application/json"}
A = {"id": "x1", "timestamp": "2026-11-27T10:00:00.000+0000", "rule": {"id": "1", "level": 9, "description": "d", "mitre": {"id": ["T1059.001"]}}}

@pytest.fixture
def cl(monkeypatch):
    guardado = []
    monkeypatch.setattr(almacen, "guardar_alerta", lambda h: guardado.append(h) or True)
    monkeypatch.setattr(almacen, "auditar", lambda *a, **k: None)
    monkeypatch.setenv("AEGIS_WAZUH_WEBHOOK_SECRETO", "s3creto"); monkeypatch.setenv("AEGIS_WAZUH_SEMANTICO", "0")
    api._ingestor = None
    c = TestClient(api.app); c.guardado = guardado; return c

def test_webhook_ok(cl):
    cuerpo = json.dumps(A).encode(); r = cl.post("/wazuh/webhook", content=cuerpo, headers=firmado(cuerpo))
    assert r.status_code == 200 and r.json() == {"aceptada": True, "guardadas": 1, "tecnica": "T1059.001"} and cl.guardado[0]["tecnica_origen"] == "wazuh"

def test_webhook_rechaza_firma_mala_o_ausente(cl):
    cuerpo = json.dumps(A).encode()
    assert cl.post("/wazuh/webhook", content=cuerpo, headers=firmado(cuerpo, "otro")).status_code == 401
    assert cl.post("/wazuh/webhook", content=cuerpo).status_code == 401 and cl.guardado == []

def test_webhook_cuerpo_invalido(cl):
    for c in (b"no json", b"[1,2]"):
        assert cl.post("/wazuh/webhook", content=c, headers=firmado(c)).status_code == 422
    grande = b"{" + b" " * (300 * 1024) + b"}"; assert cl.post("/wazuh/webhook", content=grande, headers=firmado(grande)).status_code == 413

def test_webhook_deshabilitado_sin_secreto(cl, monkeypatch):
    monkeypatch.delenv("AEGIS_WAZUH_WEBHOOK_SECRETO")
    monkeypatch.setattr(api.C, "secreto", lambda *a, **k: (_ for _ in ()).throw(FileNotFoundError()))
    assert cl.post("/wazuh/webhook", content=b"{}", headers=firmado(b"{}")).status_code == 503

def test_alertas_valida_estado(cl): assert cl.get("/alertas", params={"estado": "hackeado"}).status_code == 422

def test_script_integracion_contra_servidor_local(tmp_path):
    """El script real de Wazuh firma de forma que la API lo acepta (mismo algoritmo en ambos lados)."""
    import threading, http.server
    recibido = {}
    class H(http.server.BaseHTTPRequestHandler):
        def do_POST(s):
            cuerpo = s.rfile.read(int(s.headers["Content-Length"])); recibido["ok"] = wazuh.verificar_firma("clave", cuerpo, s.headers.get("X-AEGIS-Firma"))
            s.send_response(200); s.end_headers()
        def log_message(*a): pass
    srv = http.server.HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.handle_request, daemon=True).start()
    f = tmp_path / "a.json"; f.write_text(json.dumps(A))
    r = subprocess.run([sys.executable, "-I", str(Path("integraciones/wazuh/custom-aegis.py").resolve()), str(f), "clave", f"http://127.0.0.1:{srv.server_port}/wazuh/webhook"], capture_output=True, text=True)
    assert r.returncode == 0 and recibido["ok"] is True and "clave" not in r.stdout + r.stderr
    assert subprocess.run([sys.executable, "-I", "integraciones/wazuh/custom-aegis.py", str(f), "clave", "http://evil.example/x"], capture_output=True).returncode == 2


def test_verificar_host_cero_solo_hacia_la_propia_maquina(tmp_path):
    import pytest
    from app import wazuh
    ca = tmp_path / "ca.pem"; ca.write_text("")
    with pytest.raises(wazuh.FuenteError):
        wazuh.FuenteIndexer("https://wazuh.empresa.com:9200", usuario="u", contrasena="p", ca=str(ca), verificar_host=False)
