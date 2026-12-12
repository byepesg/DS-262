"""Emite los tokens JWT de Qdrant con acceso POR COLECCION (control de acceso por niveles; requiere service.jwt_rbac=true).
La clave maestra (secrets/qdrant_api_key.txt) firma los tokens y queda como cuenta de ADMINISTRACION (crear colecciones, snapshots); la API del dia a dia NO la usa:
  qdrant_jwt_tecnicas_ro.txt   -> solo LEE aegis_tecnicas (catalogo publico de MITRE)
  qdrant_jwt_incidentes_rw.txt -> lee y escribe aegis_incidentes (datos de la organizacion)
Un token comprometido da acceso a UNA coleccion, no a todo. Rotar: borrar los .txt y volver a correr (o cambiar la clave maestra, que los invalida todos).
Contabilidad: Qdrant NO tiene bitacora de auditoria propia; quien hizo que se registra en la API (audit_logs de Mongo, solo insercion).
Uso: .venv/bin/python -I scripts/emitir_tokens_qdrant.py [--dias 365]"""
import base64
import hashlib
import hmac
import json
import sys
import time
from pathlib import Path

R = Path(__file__).resolve().parent.parent
TOKENS = {"qdrant_jwt_tecnicas_ro.txt": [{"collection": "aegis_tecnicas", "access": "r"}],
          "qdrant_jwt_incidentes_rw.txt": [{"collection": "aegis_incidentes", "access": "rw"}]}

def b64(b: bytes) -> str: return base64.urlsafe_b64encode(b).rstrip(b"=").decode()

def emitir(clave: str, acceso: list, dias: int) -> str:
    cab = b64(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    cuerpo = b64(json.dumps({"access": acceso, "exp": int(time.time()) + dias * 86400}, separators=(",", ":")).encode())
    firma = b64(hmac.new(clave.encode(), f"{cab}.{cuerpo}".encode(), hashlib.sha256).digest())
    return f"{cab}.{cuerpo}.{firma}"

if __name__ == "__main__":
    dias = int(sys.argv[sys.argv.index("--dias") + 1]) if "--dias" in sys.argv else 365
    clave = (R / "secrets/qdrant_api_key.txt").read_text().strip()
    for nombre, acceso in TOKENS.items():
        f = R / "secrets" / nombre; f.write_text(emitir(clave, acceso, dias)); f.chmod(0o644); print("emitido:", f.name, "vence en", dias, "días")
