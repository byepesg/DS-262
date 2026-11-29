"""Configuracion central de AEGIS (servicio de busqueda). Todo sale de variables de entorno o de archivos en secrets/ (nunca de codigo)."""
import os
from pathlib import Path

RAIZ = Path(__file__).parent.parent
def secreto(nombre: str, env: str | None = None) -> str:
    if env and os.environ.get(env): return os.environ[env].strip()
    return (RAIZ / "secrets" / nombre).read_text().strip()

# --- modelo de consulta (se cambia con UNA variable; los vectores de documento se cargan con indexar.py)
MODELO = os.environ.get("AEGIS_MODELO", "q-4b-reportes")                 # carpeta en data/ft/ (local) y en el volumen de Modal
COLECCION = os.environ.get("AEGIS_COLECCION", "aegis_tecnicas")           # coleccion de Qdrant con los vectores de ESE modelo
INSTRUCCION = "Instruct: Given a security alert or detection rule title, retrieve the MITRE ATT&CK technique it matches\nQuery:"
BACKEND_EMBEDDING = os.environ.get("AEGIS_EMBEDDING", "modal")            # "modal" (API serverless) o "local" (CPU)

# --- servicios
QDRANT_URL = os.environ.get("QDRANT_URL", "http://127.0.0.1:6333")
REDIS_URL = os.environ.get("REDIS_URL", "redis://127.0.0.1:6379/0")
MONGO_URL = os.environ.get("MONGO_URL", "mongodb://127.0.0.1:27017")      # solo si se publica en compose.dev.yml
NEO4J_URI = os.environ.get("NEO4J_URI", "bolt://127.0.0.1:7687")


def token_qdrant(nombre: str) -> str:
    """Token de Qdrant con acceso a UNA coleccion (secrets/qdrant_jwt_<nombre>.txt). Si no existe, cae a la clave maestra (solo desarrollo; avisa por no ser lo recomendado)."""
    try: return secreto(f"qdrant_jwt_{nombre}.txt", f"QDRANT_JWT_{nombre.upper()}")
    except FileNotFoundError: return secreto("qdrant_api_key.txt", "QDRANT_API_KEY")
