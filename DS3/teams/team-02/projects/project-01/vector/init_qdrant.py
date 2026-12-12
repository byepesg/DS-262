#!/usr/bin/env python3
"""Crea la coleccion y los indices de payload en Qdrant. Idempotente: se puede correr N veces.

Uso (con compose.dev.yml levantado):
    python3 vector/init_qdrant.py
Variables: QDRANT_URL (def. http://127.0.0.1:6333), QDRANT_API_KEY (def. lee secrets/qdrant_api_key.txt)
"""
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from schema import COLECCION, CONFIG_COLECCION, INDICES_PAYLOAD  # noqa: E402

URL = os.environ.get("QDRANT_URL", "http://127.0.0.1:6333").rstrip("/")


def api_key() -> str:
    k = os.environ.get("QDRANT_API_KEY")
    if k:
        return k.strip()
    return (Path(__file__).parent.parent / "secrets" / "qdrant_api_key.txt").read_text().strip()


def llamar(metodo: str, ruta: str, cuerpo: dict | None = None):
    req = urllib.request.Request(
        URL + ruta,
        method=metodo,
        data=json.dumps(cuerpo).encode() if cuerpo is not None else None,
        headers={"api-key": api_key(), "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b"{}")


def main() -> int:
    estado, info = llamar("GET", f"/collections/{COLECCION}")
    if estado == 404:
        estado, resp = llamar("PUT", f"/collections/{COLECCION}", CONFIG_COLECCION)
        if estado != 200:
            print("ERROR creando coleccion:", estado, resp)
            return 1
        print(f"coleccion creada: {COLECCION}")
    elif estado == 200:
        print(f"coleccion ya existe: {COLECCION}")
    else:
        print("ERROR consultando coleccion:", estado, info)
        return 1

    for campo, tipo in INDICES_PAYLOAD.items():
        estado, resp = llamar("PUT", f"/collections/{COLECCION}/index?wait=true",
                              {"field_name": campo, "field_schema": tipo})
        print(f"  indice {campo} ({tipo}):", "ok" if estado == 200 else f"ERROR {estado} {resp}")
        if estado != 200:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
