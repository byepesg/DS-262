#!/usr/bin/env python3
"""Pasos 3 y 4: fragmentos JSONL -> embeddings (Gemini) -> upsert en Qdrant. Reanudable e idempotente.

Uso:  python3 -I vector/cargar.py [chunks.jsonl]
Requiere: Qdrant arriba (compose.dev.yml), coleccion creada (init_qdrant.py), secrets/gemini_api_key.txt
"""
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from init_qdrant import llamar  # noqa: E402
from schema import COLECCION, DIM_DENSO  # noqa: E402
from sparse import vector_disperso  # noqa: E402

RAIZ = Path(__file__).parent.parent
MODELO = "gemini-embedding-001"
URL_GEMINI = f"https://generativelanguage.googleapis.com/v1beta/models/{MODELO}:batchEmbedContents"
LOTE = 50


def clave_gemini() -> str:
    return (os.environ.get("GEMINI_API_KEY") or (RAIZ / "secrets" / "gemini_api_key.txt").read_text()).strip()


def embeber(textos: list[str]) -> list[list[float]]:
    cuerpo = {"requests": [{
        "model": f"models/{MODELO}", "content": {"parts": [{"text": t}]},
        "taskType": "RETRIEVAL_DOCUMENT", "outputDimensionality": DIM_DENSO,
    } for t in textos]}
    for intento in range(6):
        req = urllib.request.Request(URL_GEMINI, method="POST", data=json.dumps(cuerpo).encode(),
                                     headers={"x-goog-api-key": clave_gemini(), "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                vs = [e["values"] for e in json.loads(r.read())["embeddings"]]
            assert len(vs) == len(textos) and all(len(v) == DIM_DENSO for v in vs), "dimension inesperada"
            return vs
        except urllib.error.HTTPError as e:
            msg = e.read().decode()[:200]
            if e.code in (429, 500, 503) and intento < 5:
                espera = 20 * (intento + 1)
                print(f"  Gemini {e.code}; reintento en {espera}s")
                time.sleep(espera)
                continue
            raise SystemExit(f"Gemini error {e.code}: {msg}")
    raise SystemExit("Gemini: se agotaron los reintentos")


def ya_guardados(ids: list[str]) -> set[str]:
    est, r = llamar("POST", f"/collections/{COLECCION}/points",
                    {"ids": ids, "with_payload": False, "with_vector": False})
    if est != 200:
        raise SystemExit(f"Qdrant error al consultar: {est} {r}")
    return {p["id"] for p in r["result"]}


def main(ruta: Path) -> int:
    filas = [json.loads(l) for l in ruta.read_text().splitlines()]
    print(f"{len(filas)} fragmentos en {ruta.name}")
    nuevos = 0
    for i in range(0, len(filas), LOTE):
        lote = filas[i:i + LOTE]
        existentes = ya_guardados([f["punto_id"] for f in lote])
        pend = [f for f in lote if f["punto_id"] not in existentes]
        if not pend:
            print(f"lote {i // LOTE + 1}: ya estaba guardado")
            continue
        vectores = embeber([f["texto"] for f in pend])
        puntos = [{
            "id": f["punto_id"],
            "vector": {"denso": v, "disperso": vector_disperso(f["texto"])},
            "payload": {**{k: f[k] for k in ("entity_id", "tipo", "n_fragmento", "nombre", "texto", "fuente")},
                        "tacticas": f.get("tacticas", [])},
        } for f, v in zip(pend, vectores)]
        est, r = llamar("PUT", f"/collections/{COLECCION}/points?wait=true", {"points": puntos})
        if est != 200:
            raise SystemExit(f"Qdrant error al guardar: {est} {r}")
        nuevos += len(pend)
        print(f"lote {i // LOTE + 1}: +{len(pend)} guardados")
    est, r = llamar("GET", f"/collections/{COLECCION}")
    print(f"listo. nuevos: {nuevos} | puntos en la coleccion: {r['result']['points_count']}")
    return 0


if __name__ == "__main__":
    sys.exit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else RAIZ / "data" / "chunks_attack.jsonl"))
