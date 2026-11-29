"""POST a Gemini con reintentos ante limite de velocidad (429/5xx) y cache en disco para no re-gastar cuota."""
import hashlib
import json
import time
import urllib.error
import urllib.request
from pathlib import Path

CACHE = Path(__file__).parent.parent / "data" / "cache_gemini.json"


def _leer() -> dict:
    return json.loads(CACHE.read_text()) if CACHE.exists() else {}


def post(url: str, clave: str, cuerpo: dict) -> dict:
    llave = hashlib.sha256((url + json.dumps(cuerpo, sort_keys=True)).encode()).hexdigest()
    c = _leer()
    if llave in c:
        return c[llave]
    for intento in range(7):
        req = urllib.request.Request(url, method="POST", data=json.dumps(cuerpo).encode(),
                                     headers={"x-goog-api-key": clave, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                resp = json.loads(r.read())
            c = _leer(); c[llave] = resp
            CACHE.write_text(json.dumps(c))
            return resp
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 503) and intento < 6:
                time.sleep(15 * (intento + 1)); continue
            raise SystemExit(f"Gemini error {e.code}: {e.read().decode()[:200]}")
    raise SystemExit("Gemini: se agotaron los reintentos")
