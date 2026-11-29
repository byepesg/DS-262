#!/usr/bin/env python3
"""E7: reescritura con LLM (Gemini solo como LLM) + modelo local afinado. Mide acierto exacto Y de familia (T1222 ~ T1222.001).
La reescritura viene del cache de Gemini cuando existe. Solo A y B. Uso: .venv/bin/python -I vector/lab_local2.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from lab_local import BASE, CONJ, TUNED, cargar_modelo, construir, emb_docs, lista_densa, puesto, rrf  # noqa: E402
from reescribir import reescribir  # noqa: E402

fam = lambda e: e.split(".")[0]  # noqa: E731


def puesto_fam(lista, esperado):
    fe = {fam(e) for e in esperado}
    p = [i + 1 for i, e in enumerate(lista) if fam(e) in fe]
    return min(p) if p else None


def resumen(ps):
    ps = [p if p and p <= 10 else None for p in ps]      # todo se mide sobre los 10 primeros (antes se colaban aciertos hasta el puesto 40)
    n = len(ps)
    return f"{sum(p == 1 for p in ps):>2}/{n:<2}{sum(bool(p) and p <= 3 for p in ps):>3}{sum(bool(p) for p in ps):>4} {sum(1 / p for p in ps if p) / n:.3f}"


def main():
    modelo = cargar_modelo(TUNED)
    D = emb_docs(None, BASE, "passage: ")
    sp = construir(expandir_proc=400, expandir_det=150)
    datos = {}
    for s, casos in CONJ.items():
        rw = [reescribir(c["consulta"]) if len(c["consulta"].split()) > 1 else c["consulta"] for c in casos]
        Q0 = modelo.encode(["query: " + c["consulta"] for c in casos], normalize_embeddings=True, show_progress_bar=False)
        Q1 = modelo.encode(["query: " + r for r in rw], normalize_embeddings=True, show_progress_bar=False)
        datos[s] = [dict(d0=lista_densa(a, D, 40), s0=sp(c["consulta"], 40), d1=lista_densa(b, D, 40), s1=sp(r, 40), esp=c["esperado"])
                    for a, b, c, r in zip(Q0, Q1, casos, rw)]
    est = {
        "directa (k=20)":              lambda x: rrf([x["d0"], x["s0"]], k=20),
        "reescrita sola (k=20)":       lambda x: rrf([x["d1"], x["s1"]], k=20),
        "directa + reescrita (4)":     lambda x: rrf([x["d0"], x["s0"], x["d1"], x["s1"]], k=20),
        "4 listas, original x2":       lambda x: rrf([x["d0"], x["s0"], x["d1"], x["s1"]], pesos=[2, 2, 1, 1], k=20),
        "denso orig + denso reesc":    lambda x: rrf([x["d0"], x["d1"], x["s0"]], k=20),
    }
    print("formato: top1/n  top3  top10  MRR\n")
    print(f"{'estrategia':<28}| A exacto           | B exacto           | B por FAMILIA")
    for n, f in est.items():
        fila = f"{n:<28}"
        fila += f"| {resumen([puesto(f(x), x['esp']) for x in datos['A']]):<19}"
        fila += f"| {resumen([puesto(f(x), x['esp']) for x in datos['B']]):<19}"
        fila += f"| {resumen([puesto_fam(f(x), x['esp']) for x in datos['B']])}"
        print(fila)


if __name__ == "__main__":
    main()
