#!/usr/bin/env python3
"""Evalua modelos de embeddings LOCALES (sin cuota, sin red salvo la descarga del modelo) sobre los conjuntos A y B.

Para cada modelo: embebe los 808 fragmentos (cache en data/emb_local/), embebe las consultas, hace busqueda densa por
coseno (numpy) agregando por entidad (maximo de sus fragmentos), y la fusiona con el canal disperso expandido (V6) usando RRF.
Uso:  .venv/bin/python -I vector/local_eval.py [modelo ...]      (sin argumentos: todos los candidatos)
"""
import json
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from exp_sparse import construir  # noqa: E402  (canal disperso V6, en memoria)
from fusion import rrf  # noqa: E402
from lab import metricas, puesto  # noqa: E402

RAIZ = Path(__file__).parent.parent
CACHE = RAIZ / "data" / "emb_local"
CACHE.mkdir(parents=True, exist_ok=True)
INSTR_QWEN = "Instruct: Given a security alert, retrieve the MITRE ATT&CK technique that describes it\nQuery: "
MODELOS = {   # nombre -> (prefijo consulta, prefijo documento)
    "intfloat/multilingual-e5-small": ("query: ", "passage: "),
    "intfloat/multilingual-e5-base": ("query: ", "passage: "),
    "BAAI/bge-m3": ("", ""),
    "Qwen/Qwen3-Embedding-0.6B": (INSTR_QWEN, ""),
    "data/ft/q-e5-base-aegis-v1": ("query: ", "passage: "),      # afinado solo en el lado de la consulta (CPU, epoca 1)
    "data/ft/q-e5-base-aegis-v2": ("query: ", "passage: "),      # afinado solo en el lado de la consulta (GPU, mejor epoca en B)
    "data/ft/q-e5-base-aegis-v3": ("query: ", "passage: "),      # idem con datos ampliados (ATT&CK completo + grupos + Atomic)
}
# Modelos con documentos FIJOS: sus fragmentos usan los embeddings de otro modelo (el base), sin re-embeber.
DOCS_DE = {"data/ft/q-e5-base-aegis-v1": "intfloat/multilingual-e5-base",
           "data/ft/q-e5-base-aegis-v2": "intfloat/multilingual-e5-base",
           "data/ft/q-e5-base-aegis-v3": "intfloat/multilingual-e5-base"}
chunks = [json.loads(l) for l in (RAIZ / "data" / "chunks_attack.jsonl").read_text().splitlines()]
tec = [c for c in chunks if c["tipo"] == "Technique"]          # el canal de tecnicas (como en los conjuntos)
CONJ = {"A": json.loads((RAIZ / "tests" / "casos_busqueda.json").read_text()),
        "B": json.loads((RAIZ / "tests" / "casos_sigma_B.json").read_text())}


def cargar_modelo(nombre: str):
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(nombre, device="cpu", trust_remote_code=False)


def emb_docs(modelo, nombre: str, pref: str) -> np.ndarray:
    f = CACHE / (nombre.replace("/", "__") + "_docs.npy")
    if f.exists():
        return np.load(f)
    t0 = time.time()
    m = modelo.encode([pref + c["texto"] for c in tec], batch_size=16, normalize_embeddings=True, show_progress_bar=False)
    np.save(f, m)
    print(f"  docs embebidos en {time.time() - t0:.0f}s ({m.shape})", flush=True)
    return m


def lista_densa(vec: np.ndarray, D: np.ndarray, k: int = 40) -> list[str]:
    s = D @ vec
    mejor: dict[str, float] = {}
    for i in np.argsort(-s)[:200]:                  # varios fragmentos de una entidad -> se queda el mejor
        e = tec[i]["entity_id"]
        if e not in mejor:
            mejor[e] = float(s[i])
    return list(mejor)[:k]


def evaluar(nombre: str) -> dict:
    qpref, dpref = MODELOS[nombre]
    print(f"\n== {nombre}", flush=True)
    modelo = cargar_modelo(nombre)
    D = emb_docs(modelo, DOCS_DE.get(nombre, nombre), dpref)
    sp = construir(expandir_proc=400, expandir_det=150)
    out = {}
    for s, casos in CONJ.items():
        Q = modelo.encode([qpref + c["consulta"] for c in casos], batch_size=16, normalize_embeddings=True, show_progress_bar=False)
        dens = [lista_densa(q, D) for q in Q]
        disp = [sp(c["consulta"]) for c in casos]
        out[s] = {
            "denso local": metricas([puesto(d[:10], c["esperado"]) for d, c in zip(dens, casos)]),
            "hibrido local+disperso V6": metricas([puesto(rrf([d, p]), c["esperado"]) for d, p, c in zip(dens, disp, casos)]),
        }
    return out


if __name__ == "__main__":
    nombres = sys.argv[1:] or [m for m in MODELOS if m not in DOCS_DE]
    res = {n: evaluar(n) for n in nombres}
    (RAIZ / "data" / "resultados_modelos_locales.json").write_text(json.dumps(res, indent=1))
    print(f"\n{'modelo':<34}{'estrategia':<27}| A top1 top3 top10 MRR | B top1 top3 top10 MRR")
    for n, r in res.items():
        for est in ("denso local", "hibrido local+disperso V6"):
            fila = f"{n:<34}{est:<27}"
            for s in ("A", "B"):
                m = r[s][est]
                fila += f"| {m['top1']:>3}/{m['n']:<2}{m['top3']:>3}{m['top10']:>4} {m['mrr']:.3f} "
            print(fila)
