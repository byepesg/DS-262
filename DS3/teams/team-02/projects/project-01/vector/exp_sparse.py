#!/usr/bin/env python3
"""Banco de pruebas LOCAL (sin Gemini, sin cuota) del canal de palabras clave.

Replica el puntaje del vector disperso de Qdrant con modifier=idf:
    puntaje(doc) = sum_t  q_tf(t) * idf(t) * d_peso(t),   idf = ln(1 + (N - n + 0.5) / (n + 0.5))
y permite probar variantes del DOCUMENTO (expansion con ejemplos de procedimiento y estrategias de deteccion
de ATT&CK, stemming, normalizacion de longitud estilo BM25) en segundos. Mide solo el canal disperso.
Uso: python3 -I vector/exp_sparse.py
"""
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from fusion import rrf  # noqa: E402
from lab import metricas, puesto  # noqa: E402
from sparse import tokens as tokens_base  # noqa: E402

RAIZ = Path(__file__).parent.parent
stix = json.loads((RAIZ / "data" / "raw" / "enterprise-attack-20.1.json").read_text())["objects"]
por_id = {o["id"]: o for o in stix}
chunks = [json.loads(l) for l in (RAIZ / "data" / "chunks_attack.jsonl").read_text().splitlines()]

# ---------------------------------------------------------------- limpieza y stemmer
def limpiar(t: str) -> str:
    t = re.sub(r"\(Citation:[^)]*\)", "", t)
    t = re.sub(r"\[([^\]]+)\]\(https?://[^)]*\)", r"\1", t)
    return re.sub(r"</?code>", "", t)


def stem(w: str) -> str:
    """Stemmer minimo (plurales y -ing/-ed). Los ids y tokens con digitos o puntos NO se tocan."""
    if len(w) < 5 or re.search(r"[\d.\-]", w):
        return w
    for suf, rep in (("ies", "y"), ("sses", "ss"), ("ing", ""), ("ed", ""), ("es", ""), ("s", "")):
        if w.endswith(suf) and len(w) - len(suf) >= 3 and not w.endswith("ss"):
            return w[: len(w) - len(suf)] + rep
    return w


def tok(texto: str, con_stem: bool) -> list[str]:
    ts = tokens_base(texto)
    return [stem(t) for t in ts] if con_stem else ts


# ---------------------------------------------------------------- expansiones por tecnica (entity_id -> texto)
def id_tec(o):
    return next((r["external_id"] for r in o.get("external_references", []) if r.get("source_name") == "mitre-attack"), None)


tec_por_stix = {o["id"]: id_tec(o) for o in stix if o["type"] == "attack-pattern"}
proc, det = defaultdict(list), defaultdict(list)       # eid -> [textos]
for r in stix:
    if r["type"] != "relationship" or r.get("revoked"):
        continue
    if r["relationship_type"] == "uses" and r["target_ref"] in tec_por_stix:
        s = por_id.get(r["source_ref"])
        if s and s["type"] in ("malware", "tool") and not s.get("revoked") and not s.get("x_mitre_deprecated"):
            proc[tec_por_stix[r["target_ref"]]].append(f"{s['name']} {limpiar(r.get('description', ''))}")
    if r["relationship_type"] == "detects" and r["target_ref"] in tec_por_stix:
        s = por_id.get(r["source_ref"])
        if s and not s.get("revoked") and not s.get("x_mitre_deprecated"):
            for a in s.get("x_mitre_analytic_refs", []):
                an = por_id.get(a)
                if an:
                    det[tec_por_stix[r["target_ref"]]].append(limpiar(an.get("description", "")))


def recortar(textos: list[str], max_palabras: int) -> str:
    out, n = [], 0
    for t in textos:
        w = t.split()
        if n + len(w) > max_palabras:
            break
        out.append(t); n += len(w)
    return " ".join(out)


# ---------------------------------------------------------------- indice y evaluacion
def construir(expandir_proc=0, expandir_det=0, con_stem=False, bm25=False):
    docs = defaultdict(str)                      # entidad -> texto (se juntan los fragmentos)
    for c in chunks:
        if c["tipo"] == "Technique":
            docs[c["entity_id"]] += " " + c["texto"]
    for e in docs:
        if expandir_proc:
            docs[e] += " " + recortar(proc.get(e, []), expandir_proc)
        if expandir_det:
            docs[e] += " " + recortar(det.get(e, []), expandir_det)
    tf = {e: Counter(tok(t, con_stem)) for e, t in docs.items()}
    N = len(tf)
    df = Counter(t for c in tf.values() for t in c)
    largo = {e: sum(c.values()) for e, c in tf.items()}
    prom = sum(largo.values()) / N
    inv = defaultdict(list)
    for e, c in tf.items():
        for t, f in c.items():
            if bm25:                            # saturacion de tf + normalizacion de longitud (k1=1.2, b=0.75)
                w = f * 2.2 / (f + 1.2 * (0.25 + 0.75 * largo[e] / prom))
            else:
                w = float(f)
            inv[t].append((e, w))
    idf = {t: math.log(1 + (N - n + 0.5) / (n + 0.5)) for t, n in df.items()}

    def buscar(q: str, k=40) -> list[str]:
        pts = defaultdict(float)
        for t, qf in Counter(tok(q, con_stem)).items():
            for e, w in inv.get(t, ()):
                pts[e] += qf * idf[t] * w
        return [e for e, _ in sorted(pts.items(), key=lambda x: (-x[1], x[0]))[:k]]
    return buscar


def cargar(f):
    return json.loads((RAIZ / "tests" / f).read_text())


CONJ = {"A": cargar("casos_busqueda.json"), "B": cargar("casos_sigma_B.json")}
VARIANTES = {
    "V0 base (actual)":            dict(),
    "V1 + stemming":               dict(con_stem=True),
    "V2 + BM25 (longitud)":        dict(bm25=True),
    "V3 + ejemplos procedimiento 150": dict(expandir_proc=150),
    "V4 + ejemplos procedimiento 400": dict(expandir_proc=400),
    "V5 + estrategias deteccion 150":  dict(expandir_det=150),
    "V6 + proc400 + det150":       dict(expandir_proc=400, expandir_det=150),
    "V7 + proc400 + det150 + stem + BM25": dict(expandir_proc=400, expandir_det=150, con_stem=True, bm25=True),
    "V8 + proc400 + det150 + BM25": dict(expandir_proc=400, expandir_det=150, bm25=True),
}

if __name__ == "__main__":
    print(f"{'variante (solo canal de palabras clave)':<42}| A top1 top3 top10 MRR | B top1 top3 top10 MRR")
    for nombre, kw in VARIANTES.items():
        f = construir(**kw)
        fila = f"{nombre:<42}"
        for s in ("A", "B"):
            m = metricas([puesto(f(c["consulta"])[:10], c["esperado"]) for c in CONJ[s]])
            fila += f"| {m['top1']:>3}/{m['n']:<2}{m['top3']:>3}{m['top10']:>4} {m['mrr']:.3f} "
        print(fila)
