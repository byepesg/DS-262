"""Laboratorio de experimentos de recuperacion. Todo lo de Gemini y Qdrant se guarda en cache en data/,
asi cambiar la estrategia de fusion no gasta cuota. Uso: ver vector/experimentos.py"""
import json
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from cargar import MODELO, clave_gemini  # noqa: E402
from init_qdrant import llamar  # noqa: E402
from reescribir import reescribir  # noqa: E402
from schema import COLECCION, DIM_DENSO  # noqa: E402
from sparse import vector_disperso  # noqa: E402

RAIZ = Path(__file__).parent.parent
C_EMB = RAIZ / "data" / "cache_emb_query.json"
C_LISTAS = RAIZ / "data" / "lab_listas.json"
LIMITE = 40


def _j(p: Path) -> dict:
    return json.loads(p.read_text()) if p.exists() else {}


def emb_lote(textos: list[str]) -> dict[str, list[float]]:
    """Embeddings de consulta, en lotes de 50, con cache por texto y reintentos ante 429."""
    c = _j(C_EMB)
    pend = [t for t in dict.fromkeys(textos) if t not in c]
    for i in range(0, len(pend), 25):                 # 25 por lote + pausa: ~75 peticiones/min, bajo el limite de 100
        if i:
            time.sleep(20)
        lote = pend[i:i + 25]
        cuerpo = {"requests": [{"model": f"models/{MODELO}", "content": {"parts": [{"text": t}]},
                                "taskType": "RETRIEVAL_QUERY", "outputDimensionality": DIM_DENSO} for t in lote]}
        for intento in range(8):
            req = urllib.request.Request(
                f"https://generativelanguage.googleapis.com/v1beta/models/{MODELO}:batchEmbedContents", method="POST",
                data=json.dumps(cuerpo).encode(), headers={"x-goog-api-key": clave_gemini(), "Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(req, timeout=90) as r:
                    for t, e in zip(lote, json.loads(r.read())["embeddings"]):
                        c[t] = e["values"]
                break
            except urllib.error.HTTPError as e:
                if e.code in (429, 500, 503) and intento < 7:
                    time.sleep(30 * (intento + 1)); continue
                raise SystemExit(f"Gemini {e.code}: {e.read().decode()[:200]}")
        C_EMB.write_text(json.dumps(c))
    return {t: c[t] for t in textos}


def _lista(consulta: dict, using: str) -> list[str]:
    cuerpo = {"query": consulta, "using": using, "limit": LIMITE * 2, "with_payload": ["entity_id"],
              "filter": {"must": [{"key": "tipo", "match": {"value": "Technique"}}]}}
    est, r = llamar("POST", f"/collections/{COLECCION}/points/query", cuerpo)
    if est != 200:
        raise SystemExit(f"Qdrant {est}: {r}")
    vistos, out = set(), []
    for p in r["result"]["points"]:
        e = p["payload"]["entity_id"]
        if e not in vistos:
            vistos.add(e); out.append(e)
    return out[:LIMITE]


def preparar(consultas: list[str]) -> dict[str, dict]:
    """Para cada consulta: reescritura (Gemini, cacheada) y 4 listas crudas: denso/disperso x original/reescrita."""
    listas = _j(C_LISTAS)
    pend = [q for q in dict.fromkeys(consultas) if q not in listas]
    if pend:
        rw = {q: (reescribir(q) if len(q.split()) > 1 else q) for q in pend}
        emb = emb_lote(pend + [rw[q] for q in pend])
        for q in pend:
            listas[q] = {"rw": rw[q],
                         "d0": _lista(emb[q], "denso"),
                         "s0": _lista(vector_disperso(q), "disperso"),
                         "d1": _lista(emb[rw[q]], "denso"),
                         "s1": _lista(vector_disperso(rw[q]), "disperso")}
        C_LISTAS.write_text(json.dumps(listas))
    return {q: listas[q] for q in consultas}


def puesto(lista: list[str], esperado: list[str]) -> int | None:
    p = [lista.index(e) + 1 for e in esperado if e in lista]
    return min(p) if p else None


def metricas(puestos: list[int | None]) -> dict:
    n = len(puestos)
    return {"top1": sum(1 for p in puestos if p == 1), "top3": sum(1 for p in puestos if p and p <= 3),
            "top10": sum(1 for p in puestos if p and p <= 10),
            "mrr": round(sum(1 / p for p in puestos if p) / n, 3), "n": n}
