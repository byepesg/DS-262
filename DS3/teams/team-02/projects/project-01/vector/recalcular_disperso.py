#!/usr/bin/env python3
"""Recalcula SOLO el vector disperso de todos los puntos (sin llamar a Gemini). Usar si cambia sparse.py."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from init_qdrant import llamar  # noqa: E402
from schema import COLECCION  # noqa: E402
from expansion import texto_expansion  # noqa: E402
from sparse import vector_disperso  # noqa: E402

def texto_disperso(f: dict) -> str:
    """Texto que alimenta el vector disperso: el fragmento y, solo en el primero de cada tecnica, la expansion."""
    if f["tipo"] == "Technique" and f["n_fragmento"] == 0:
        return f["texto"] + " " + texto_expansion(f["entity_id"])
    return f["texto"]


ruta = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent.parent / "data" / "chunks_attack.jsonl"
filas = [json.loads(l) for l in ruta.read_text().splitlines()]
for i in range(0, len(filas), 100):
    lote = filas[i:i + 100]
    est, r = llamar("PUT", f"/collections/{COLECCION}/points/vectors?wait=true", {"points": [
        {"id": f["punto_id"], "vector": {"disperso": vector_disperso(texto_disperso(f))}} for f in lote]})
    if est != 200:
        raise SystemExit(f"error {est}: {r}")
print(f"disperso recalculado en {len(filas)} puntos")
