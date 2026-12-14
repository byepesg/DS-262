"""Crea la coleccion `aegis_incidentes` en Qdrant (ADMINISTRACION: usa la clave maestra, no el token de la API). Uso: .venv/bin/python -I scripts/crear_coleccion_incidentes.py"""
import sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R))
from qdrant_client import QdrantClient  # noqa: E402

from app import config as C, memoria  # noqa: E402

c = QdrantClient(url=C.QDRANT_URL, api_key=C.secreto("qdrant_api_key.txt", "QDRANT_API_KEY"), timeout=10)
memoria.crear_coleccion(c); print("coleccion lista:", memoria.COLECCION, c.get_collection(memoria.COLECCION).config.params.sparse_vectors)
