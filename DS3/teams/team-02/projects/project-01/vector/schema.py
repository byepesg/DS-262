"""Definicion de la coleccion threat_knowledge. Un solo lugar para ajustar parametros."""
import os

COLECCION = "threat_knowledge"

# gemini-embedding-001 permite reducir la dimension (768 / 1536 / 3072). 768 = menos RAM y casi la misma calidad.
# VERIFICAR con el primer embedding real: len(vector) debe ser igual a este valor.
DIM_DENSO = int(os.environ.get("AEGIS_DIM_DENSO", "768"))

CONFIG_COLECCION = {
    "vectors": {
        "denso": {"size": DIM_DENSO, "distance": "Cosine"},
    },
    "sparse_vectors": {
        # palabras clave (IDs como T1021, nombres de herramientas, CVEs); idf pondera lo raro
        "disperso": {"modifier": "idf"},
    },
    "hnsw_config": {"m": 16, "ef_construct": 128},      # ajustar con benchmark
    "quantization_config": {"scalar": {"type": "int8", "quantile": 0.99, "always_ram": True}},
}

# Indices de payload: sin ellos el filtrado durante la busqueda es lento.
INDICES_PAYLOAD = {
    "tipo": "keyword",
    "tacticas": "keyword",      # lista de shortnames (ej. "stealth"); filtro jerarquico
    "entity_id": "keyword",
    "en_kev": "bool",
    "cvss": "float",
    "epss": "float",
    "fecha": "datetime",
}

# Campos del payload de cada punto (ver docs/CONTRATO_IDS.md):
# entity_id, tipo, n_fragmento, texto, fuente, [cvss, epss, en_kev, fecha]
