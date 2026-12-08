#!/usr/bin/env python3
"""Agrega el campo `tacticas` al payload de los puntos ya cargados. NO regenera embeddings ni usa Gemini."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from init_qdrant import llamar  # noqa: E402
from schema import COLECCION  # noqa: E402

ruta = Path(__file__).parent.parent / "data" / "chunks_attack.jsonl"
filas = [json.loads(l) for l in ruta.read_text().splitlines()]
for i in range(0, len(filas), 100):
    ops = [{"set_payload": {"payload": {"tacticas": f["tacticas"]}, "points": [f["punto_id"]]}} for f in filas[i:i + 100]]
    est, r = llamar("POST", f"/collections/{COLECCION}/points/batch?wait=true", {"operations": ops})
    if est != 200:
        raise SystemExit(f"error {est}: {r}")
print(f"tacticas escritas en {len(filas)} puntos")
