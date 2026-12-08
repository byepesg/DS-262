"""Que le falta a esta instalacion para funcionar al completo, y COMO conseguirlo. Una sola fuente de verdad: la usan /salud (la pantalla puede mostrarlo) y scripts/configurar.py (que lo pregunta al montar).
Cada falta dice si es OBLIGATORIA (sin ella una parte no funciona) u OPCIONAL (hay una alternativa o una degradacion explicada)."""
from __future__ import annotations

import os
import socket
from pathlib import Path
from urllib.parse import urlparse

from . import config as C
from . import llm


def _hay(nombre: str) -> bool:
    return (C.RAIZ / "secrets" / nombre).is_file() and (C.RAIZ / "secrets" / nombre).stat().st_size > 0


def _alcanzable(url: str) -> bool:
    u = urlparse(url)
    try:
        with socket.create_connection((u.hostname, u.port or (443 if u.scheme == "https" else 80)), timeout=1.5): return True
    except OSError: return False


def faltantes() -> list[dict]:
    f: list[dict] = []
    for n in ("qdrant_api_key", "mongo_root_password", "mongo_app_password", "redis_password", "neo4j_password"):
        if not _hay(f"{n}.txt"): f.append({"id": "secretos", "nivel": "obligatoria", "falta": "claves de las bases de datos", "como": "sh scripts/gen-secrets.sh"}); break
    for n in ("qdrant_jwt_tecnicas_ro", "qdrant_jwt_incidentes_rw"):
        if not _hay(f"{n}.txt"): f.append({"id": "tokens_qdrant", "nivel": "obligatoria", "falta": "tokens por coleccion de Qdrant", "como": ".venv/bin/python scripts/emitir_tokens_qdrant.py (con Qdrant ya arriba)"}); break
    if C.BACKEND_EMBEDDING == "modal":
        if not (os.environ.get("MODAL_TOKEN_ID") or _hay("modal_token_id.txt") or (Path.home() / ".modal.toml").is_file()):
            f.append({"id": "embedding", "nivel": "obligatoria", "falta": "credenciales de Modal (el buscador calcula el vector de tu consulta alli)", "como": "crea un token en modal.com y guardalo con scripts/configurar.py, o usa AEGIS_EMBEDDING=local (necesita el modelo en data/ft/, ~26 GB, y es mas lento)"})
    elif not (C.RAIZ / f"data/ft/{C.MODELO}/final").exists():
        f.append({"id": "embedding", "nivel": "obligatoria", "falta": f"el modelo local data/ft/{C.MODELO}/final", "como": "bajarlo del volumen de Modal, o usar AEGIS_EMBEDDING=modal"})
    orden = llm._orden()
    if not orden:
        f.append({"id": "llm", "nivel": "opcional", "falta": "LLM desactivado: el chat responde con un resumen automatico (sin redaccion fluida)", "como": "quita AEGIS_LLM=ninguno y configura un proveedor con scripts/configurar.py"})
    else:
        def listo(n: str) -> bool:
            if n == "gemini": return _hay("gemini_api_key.txt") or bool(os.environ.get("GEMINI_API_KEY"))
            p = llm.PROVEEDORES.get(n)
            if not p: return False
            if p.get("local"): return _alcanzable(p["url"])
            return _hay(p["clave"]) or bool(os.environ.get(p["env"]))
        if not any(listo(n) for n in orden):
            f.append({"id": "llm", "nivel": "opcional", "falta": "ningun LLM con clave o servidor local alcanzable: el chat usa el resumen automatico", "como": "una API gratuita (Gemini, NVIDIA, Groq) o uno local con Ollama: scripts/configurar.py"})
    if os.environ.get("AEGIS_WAZUH_FUENTE", "ninguna").lower() not in ("indexer", "archivo", "webhook"):
        f.append({"id": "wazuh", "nivel": "opcional", "falta": "ninguna fuente de Wazuh conectada: solo se ven datos de demostracion", "como": "AEGIS_WAZUH_FUENTE=indexer|archivo|webhook; ver docs/WAZUH_DOCKER.md"})
    return f
